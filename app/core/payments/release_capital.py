import os
import json
import math
from config import logger
from config import settings
from operator import itemgetter
from datetime import timedelta
from app.core.common.enums import ReferenceTypes
from app.core.common.helpers import get_base_records
from app.core.common.enums import DisbursementStatus
from constants_and_utils.utils.helpers import recursive_get
from .handling_exceptions import handle_exceptions_payments
from app.core.payments.event_notification import EventNotification
from app.core.common.enums import ReleaseCapital as EnumReleaseCapital
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.disbursement_request.transition_process import TransitionProcess
from app.core.common.utils import (
    get_now, parse_date
)
from app.core.common.exceptions import (
    CreditLineNotFound,
    DisbursementNotFound
)
from app.core.disbursement_request.helpers import (
    check_ordinary_or_rotative_credit,
    get_capital_paid_from_calc
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    ProductsQuerySet,
    ReleaseCapitalQuerySet
)


class ReleaseCapital:
    def __init__(self):
        self.error = None
        self.extra = None

    @handle_exceptions_payments
    def execute(self, credit_line_id: object):
        self.credit_line = self.get_credit_line(credit_line_id)

        if not self.credit_line:
            self.error = CreditLineNotFound().message
            raise CreditLineNotFound

        logger.info("Release capital, credit_line: {}".format(
            self.credit_line['uid']))

        active_disbursements = self.get_active_disbursements()
        if not active_disbursements:
            self.error = DisbursementNotFound().message
            raise DisbursementNotFound
        total_capital = 0
        paid_capital = 0
        paid_capital_disbursement = 0
        at_least_one_is_late = False
        late_quota = None
        for disbursement in active_disbursements:
            total_capital += float(disbursement.principal)
            payments = self.get_disbursement_payments(disbursement)

            if not payments:
                logger.error("Release capital, payments not found disbursement: {}".format(
                     disbursement['uid']))

            last_payments = payments[-1]

            if not isinstance(payments, list):
                continue

            disbursement_debt = DisbursementHandler.disbursement_calculator_object({
                "disbursement": disbursement['uid'],
                "date":  last_payments['date_at']
            })
            data_from_debt = disbursement_debt[1].get('response', []).get('data', [])
            paid_capital_disbursement = get_capital_paid_from_calc(
                data_from_debt.get('payment', []).get(disbursement['uuid'], []))

            paid_capital += paid_capital_disbursement
            self.close_disbursement_if_apply(
                disbursement,
                data_from_debt.get('total', {})['0'],
                last_payments['date_at']
            )
            self.update_disbursement_quotas(disbursement, last_payments,
                                            paid_capital_disbursement)
            late_quota = self.update_late_days(disbursement)
            EventNotification.notify_billing_quota_paid_or_arrears(
                disbursement=disbursement,
                last_payments=last_payments,
                reference_type=ReferenceTypes.PAYMENT
            )
            at_least_one_is_late = True if (late_quota or at_least_one_is_late) else False
            logger.info("Release capital, disbursement: {} OK".format(
                disbursement['uid']
            ))

        self.block_unblock_line_if_apply(at_least_one_is_late)
        self.balance_update(total_capital, paid_capital)
        self.check_release_capital_after_payment(credit_line_id)

    def get_credit_line(self, credit_line_id: object) -> object:
        query_credit_line = {
            'id': credit_line_id,
            'deleted_at': None
        }
        credit_line = CreditLinesQuerySet.get_by_line(query_credit_line)

        return credit_line

    def get_active_disbursements(self) -> dict:
        query_active_disbursements = {
            'credit_line_id': str(self.credit_line.id),
            'is_active': True
        }
        order_by = '+created_at'
        active_disbursements = DisbursementQuerySet \
            .find_order(query_active_disbursements, order_by)

        return active_disbursements

    def get_disbursement_payments(self, disbursement: object) -> object:
        query_payments = {
            'disbursement_id': str(disbursement.id)
        }
        payments = PaymentsQuerySet.find_all(query_payments, not_order=False)

        return payments

    def close_disbursement_if_apply(self, disbursement: object,
                                    debt_disbursement: dict,
                                    date_close_disbursement: str):

        total_remain = debt_disbursement['daypay']['total']
        if total_remain > int(os.environ.get("CAPITAL_TOLERANCE_VALUE", 10)):
            return

        record = {
            'id': disbursement.id
        }
        data_to_update = {
            'is_active': False,
            'updated_at': get_now(),
            'closed_at': date_close_disbursement
        }

        disbursement = DisbursementQuerySet.update(record, data_to_update)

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
        value_to_consider_paid = int(os.environ.get("TOLERANCE_VALUE_QUOTA_PAID", 0))
        last_payment_date = last_payments['date_at']

        quotas = list(filter(lambda quota: str(quota[
            'start_date']) <= last_payment_date, disbursement.quotas))

        update_quotas = []
        quotas_paid = []

        for quota in quotas:
            quota = dict(quota)
            remain = paid_capital - float(quota['charges']['capital'])
            if quota['is_late'] != 0 and (remain + value_to_consider_paid) >= 0:
                quota = self.set_late(quota, last_payment_date, False)
                quotas_paid.append(quota)

            paid_capital = remain
            update_quotas.append(quota)

        self.all_quotas_paid_to_payment(quotas_paid, last_payments)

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

    def all_quotas_paid_to_payment(self, quotas: list, payment: dict):
        debt_left = json.loads(payment['debt_left'])
        debt_left['quotas_paid'] = quotas

        query_payment = {
            "id": payment["id"]
        }

        data_payment_to_update = {
            "debt_left": json.dumps(debt_left),
            "updated_at": get_now()
        }

        PaymentsQuerySet.update(
            query_payment,
            data_payment_to_update
        )

    def merge_quotas(self, quotas: list, quotas_updated: list) -> list:
        for indice, quota in enumerate(quotas):
            for quota_updated in quotas_updated:
                if quota['uuid'] == quota_updated['uuid']:
                    quotas[indice] = quota_updated
                    break
        return quotas

    def set_late(self, quota: dict, date: str, status=None) -> dict:
        if status is False and quota['is_late'] and int(
                quota['is_late']) == 1 and date > quota['payment_date']:
            quota['late_till'] = date

        if status is False:
            quota['is_late'] = 1 if status else 0
        else:
            quota['is_late'] = status

        quota['updated_at'] = get_now()
        return quota

    def update_late_days(self, disbursement: object) -> dict:
        today = parse_date(get_now(False), False)
        days = 0

        updated_disbursement = DisbursementQuerySet \
            .find({'id': disbursement.id})

        quotas = list(filter(lambda quota: not quota['deleted_at'] and quota[
            'is_late'] == 1, updated_disbursement.quotas))

        late_quota = []

        # Order ascending
        if quotas:
            late_quota = sorted(quotas, key=itemgetter('quota_number'))[0]

        if late_quota:
            days = (today - parse_date(late_quota['payment_date'], False))
            days = days / timedelta(days=1)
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

        data_log = {
            "Credit_line": self.credit_line['uid'],
            "amount_allowed": amount_allowed,
            "total_capital": total_capital,
            "paid_capital": paid_capital,
            "balance": balance,
            "amount_enabled": amount_enabled
        }

        logger.info("Data release capital: \n {}".format(data_log))

        balance_tolerance_value = recursive_get(
            settings.TOLERANCE_VALUES,
            'balanceTolerance'
        )

        if balance <= float(balance_tolerance_value):
            balance = 0

        record_credit_line = {
            'id': self.credit_line.id
        }
        update_credit_line = {
            'balance': math.ceil(balance)
        }
        # ordinary credit line validation according to the product
        product = ProductsQuerySet.find({'uuid': self.credit_line.product_id})
        update_credit_line = check_ordinary_or_rotative_credit(
            product.allow_capital_reuse,
            balance,
            amount_enabled,
            update_credit_line
        )

        CreditLinesQuerySet.update(record_credit_line, update_credit_line)

    def check_release_capital_after_payment(self, credit_line_id: str):
        record_release_capital = ReleaseCapitalQuerySet.find({
            'credit_line_id': credit_line_id,
            'status': EnumReleaseCapital.PENDING.value
        })

        if not record_release_capital:
            return

        ReleaseCapitalQuerySet.update(
            {'id': str(record_release_capital.id)},
            {'status': EnumReleaseCapital.PROCESSED.value}
        )
