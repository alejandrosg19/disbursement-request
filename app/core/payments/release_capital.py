from app.core.common.helpers import get_base_records
from app.core.disbursement_request.transition_process import TransitionProcess
import os
import math
from datetime import timedelta
from app.core.common.enums import CreditLineStatus
from app.core.common.enums import DisbursementStatus
from app.core.common.utils import (
    get_now, parse_date,
    bytes_to_json,
    format_mongo_object
    )
from app.core.payments.event_notification import EventNotification
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    ProductsQuerySet
    )
from app.core.common.exceptions import (
    CreditLineNotFound,
    DisbursementNotFound
    )
from .handling_exceptions import handle_exceptions_payments


class ReleaseCapital:
    def __init__(self):
        self.error = None

    @handle_exceptions_payments
    def execute(self, credit_line_id: object):
        self.credit_line = self.get_credit_line(credit_line_id)

        if not self.credit_line:
            self.error = CreditLineNotFound().message
            raise CreditLineNotFound

        active_disbursements = self.get_active_disbursements()
        if not active_disbursements:
            self.error = DisbursementNotFound().message
            raise DisbursementNotFound

        total_capital = 0
        paid_capital = 0
        at_least_one_is_late = False
        late_quota = None
        for disbursement in active_disbursements:
            total_capital += disbursement.principal
            payments = self.get_disbursement_payments(disbursement)
            if not payments:
                continue
            paid_capital += self.get_capital_paid(payments)
            last_payments = payments[-1]
            self.close_disbursement_if_apply(disbursement, last_payments)
            self.update_disbursement_quotas(disbursement, last_payments,
                                            paid_capital)
            late_quota = self.update_late_days(disbursement)
            EventNotification.notify_quota_paid(disbursement)
            at_least_one_is_late = True if late_quota else False
        self.block_unblock_line_if_apply(at_least_one_is_late)
        self.balance_update(total_capital, paid_capital)

    def get_credit_line(self, credit_line_id: object) -> object:
        query_credit_line = {
            'id': credit_line_id,
            'deleted_at': None
        }
        credit_line = CreditLinesQuerySet.get_by_line(query_credit_line)

        return credit_line

    def get_active_disbursements(self) -> object:
        query_active_disbursements = {
            'credit_line_id': str(self.credit_line.id),
            'is_active': True
        }
        order_by = '-created_at'
        active_disbursements = DisbursementQuerySet \
            .find_order(query_active_disbursements, order_by)

        return active_disbursements

    def get_disbursement_payments(self, disbursement: object) -> object:
        query_payments = {
            'application_id': str(disbursement.id)
        }
        payments = PaymentsQuerySet.find_all(query_payments, not_order=True)

        return payments

    def get_capital_paid(self, payments: object) -> float:
        return sum(float(pay['capital']) for pay in payments)

    def close_disbursement_if_apply(self, disbursement: object,
                                    last_payments: dict):
        meta_calculate = PaymentsQuerySet \
            .get_meta(last_payments['meta_calculate'])
        meta_calculate = bytes_to_json(meta_calculate)
        total_remain = meta_calculate['todayToPay']['total']
        if total_remain > int(os.environ['CAPITAL_TOLERANCE_VALUE']):
            return

        record = {
            'id': disbursement.id
        }
        data_to_update = {
            'flow_state': DisbursementStatus.PAID.value,
            'is_active': False,
            'updated_at': get_now(),
            'deleted_at': get_now(),
            'closed_at': last_payments['date_at']
        }

        DisbursementQuerySet.update(record, data_to_update)

        data = {
            'reason': 'payments completed'
        }
        params = {
            'state': DisbursementStatus.PAID.value
        }
        _, product, _ = get_base_records(
            {'productId': disbursement.product_id})

        product_transitions = ProductsQuerySet.get_transitions_config(product)
        transition_processor = TransitionProcess(
            data=data,
            params=params,
            disbursement=disbursement,
            transitions=product_transitions,
            product=product
        )
        transition_processor.run()

    def update_disbursement_quotas(self, disbursement: object,
                                   last_payments: dict, paid_capital: float):
        value_to_consider_paid = 100
        last_payment_date = last_payments['date_at']

        quotas = list(filter(lambda quota: str(quota['start_date'])
                             <= last_payment_date, disbursement.quotas))
        update_quotas = []
        for quota in quotas:
            quota = dict(quota)
            remain = paid_capital - quota['charges']['capital']
            if quota['is_late'] != 0 and (remain + value_to_consider_paid) > 0:
                quota = self.set_late(quota, last_payment_date, False)

            paid_capital = remain
            update_quotas.append(quota)

        if update_quotas:
            merge_quotas = self.merge_quotas(disbursement.quotas,
                                             update_quotas)

        record = {
            'id': disbursement.id
        }
        data = {
            'quotas': merge_quotas if update_quotas else quotas
        }
        DisbursementQuerySet.update(record, data)

    def merge_quotas(self, quotas: list, quotas_updated: list) -> list:
        for indice, quota in enumerate(quotas):
            for quota_updated in quotas_updated:
                if quota['uuid'] == quota_updated['uuid']:
                    quotas[indice] = quota_updated
                    break
        return quotas

    def set_late(self, quota: dict, date: str, status=None) -> dict:
        if status is False and quota['is_late'] and int(quota['is_late']) == 1:
            if date > quota['payment_date']:
                quota['late_till'] = date

        quota['is_late'] = 1 if status else 0 if status is False else status
        quota['updated_at'] = get_now()

        return quota

    def update_late_days(self, disbursement: object) -> dict:
        today = parse_date(get_now(False), False)
        days = 0

        updated_disbursement = DisbursementQuerySet \
            .find({'id': disbursement.id})

        quotas = list(filter(lambda quota: not quota['deleted_at']
                             and quota['is_late'] == 1,
                             updated_disbursement.quotas))
        late_quota = quotas[-1] if quotas else []

        if late_quota:
            days = (today - parse_date(late_quota['payment_date'], False))
            days = days/timedelta(days=1)
            days = days if days > 0 else 0

        record = {
            'id': disbursement.id
        }
        data = {
            'days_late': round(days),
            'updated_at': get_now()
        }
        DisbursementQuerySet.update(record, data)
        return late_quota

    def block_unblock_line_if_apply(self, is_late: bool):
        is_blocked = False
        is_blocked = True if is_late else is_blocked
        record = {
            'id': self.credit_line.id
        }
        update = {
            'is_blocked': is_blocked,
            'updated_at': get_now()
        }
        CreditLinesQuerySet.update(record, update)

    def balance_update(self, total_capital: float, paid_capital: float):
        amount_allowed = self.credit_line['amount_allowed']
        balance = total_capital - paid_capital
        amount_enabled = amount_allowed - balance
        amount_enabled = 0 if amount_enabled < 0 else amount_enabled
        if balance <= int(os.environ.get("BALANCE_TOLERANCE_VALUE", 1000)):
            balance = 0
            amount_enabled = amount_allowed

        record_credit_line = {
            'id': self.credit_line.id
        }
        update_credit_line = {
            'balance': math.ceil(balance)
        }
        # ordinary credit line validation according to the product
        product = ProductsQuerySet.find({'uuid': self.credit_line.product_id})
        product = format_mongo_object(product)
        data = ProductsQuerySet.get_calculation_config(product)

        if data.get("ordinary_credit", None):
            if balance == 0:
                update_credit_line['state'] = CreditLineStatus.PAID.value
                update_credit_line['is_active'] = False
                update_credit_line['deleted_at'] = get_now()
        else:
            update_credit_line['amount_enabled'] = math.ceil(amount_enabled)
        CreditLinesQuerySet.update(record_credit_line, update_credit_line)
