import math
from datetime import timedelta
from operator import itemgetter
from app.core.payments_v2.handle_error import handle_exceptions_payments
from config import logger, settings
from app.core.common.enums import DisbursementStatus
from app.core.common.utils import get_now, parse_date
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.helpers import format_quotas_calculator, get_base_records
from app.core.disbursement_request.transition_process import TransitionProcess
from app.core.disbursement_request.helpers import (
    check_ordinary_or_rotative_credit,
    get_capital_paid
)
from app.core.common.exceptions import (
    CreditLineNotFound
)
from app.core.disbursement_request.components.handler import ComponentsHandler
from app.core.common.enums import NotificationType
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    ProductsQuerySet
)


class ReleaseCapital:
    def __init__(self):
        self.error = None
        self.extra = None

    @handle_exceptions_payments
    def execute(self, credit_line_id: str, amortized_payments: dict):
        self.credit_line = self.get_credit_line(credit_line_id)
        logger.info("Release capital, credit_line: {}".format(
            self.credit_line['uid']))

        if not self.credit_line:
            self.error = CreditLineNotFound().message
            raise CreditLineNotFound

        paid_capital = 0
        total_capital = 0
        quotas_to_update = {}
        at_least_one_is_late = False

        for payment_id, amortized_data in amortized_payments.items():
            self.payment = PaymentsQuerySet.find_first({'id': payment_id})

            quotas_to_update = (amortized_data.get(
                'new_payment_plan', []
            ) or amortized_data.get('quotas_modified'))

            disbursement = self.update_modified_quotas(
                quotas_to_update,
                amortized_data.get('disbursement_uid')
            )
            self.validate_and_close_disbursement(
                amortized_data.get('disbursement_uid'))

            total_capital += float(disbursement.principal)
            payments = self.get_disbursement_payments(disbursement)
            paid_capital += get_capital_paid(payments)

            late_quota = self.update_late_days(disbursement)
            at_least_one_is_late = True if (
                late_quota or at_least_one_is_late) else False
            logger.info("Release capital, disbursement: {} OK".format(
                disbursement['uid']
            ))

            ComponentsHandler(
                notification_types=[
                    NotificationType.BILLING_PAYMENT.value
                ],
                disbursement=disbursement,
                extra_information=self.payment
            ).run()

        self.block_unblock_line_if_apply(at_least_one_is_late)
        self.balance_update(total_capital, paid_capital)

    def get_credit_line(self, credit_line_id: object) -> object:
        query_credit_line = {
            'id': credit_line_id,
            'deleted_at': None
        }
        credit_line = CreditLinesQuerySet.get_by_line(query_credit_line)

        return credit_line

    def update_modified_quotas(self, quotas: dict, disbursement_uid: str):
        data_update = {}
        for new_quota in quotas:
            single_quota = format_quotas_calculator(
                new_quota,
                new_quota['quota'],
                new_quota['init_payment_date']
            )
            single_quota['is_late'] = 0 if new_quota['paid'] else None

            if new_quota['paid']:
                # Quota Paid
                if new_quota.get("modified_at", None):
                    single_quota["updated_at"] = new_quota["modified_at"]

                # Quota deleted
                elif new_quota['total_quota_value'] == 0:
                    single_quota["deleted_at"] = get_now(True)

            key_quota = "set__quotas__{}".format(
                int(new_quota['quota']) - 1
            )
            data_update[key_quota] = single_quota

        record = DisbursementQuerySet.update(
            {'uid': disbursement_uid},
            data_update
        )
        return record

    def validate_and_close_disbursement(self, disbursement_uid) -> None:
        """_summary_

        Args:
            new_quotas (dict): _description_
        """
        disbursement = DisbursementQuerySet.find({'uid': disbursement_uid})
        if not disbursement:
            logger.error(
                f"Error clousing Disbursment {disbursement_uid} not found")
            return
        quotas_to_pay = [item for item in disbursement.quotas if item[
            "charges"]["capital"] > 0 and item["is_late"] is None]
        print(len(quotas_to_pay))
        if not quotas_to_pay:
            self.pay_disbursement(disbursement)

    def pay_disbursement(self, disbursement: object):
        record = {
            'id': disbursement.id
        }
        data = {
            'is_active': False,
            'updated_at': get_now()
        }
        disbursement = DisbursementQuerySet.update(record, data)
        data = {
            'reason': 'payments completed',
            'updated_at': get_now(),
            'closed_at': get_now(),
            'days_late': 0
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

    def get_disbursement_payments(self, disbursement: object) -> object:
        query_payments = {
            'disbursement_id': str(disbursement.id)
        }
        payments = PaymentsQuerySet.find_all(query_payments, not_order=False)

        return payments

    def update_late_days(self, disbursement: object) -> dict:
        today = parse_date(get_now(False), False)
        days = 0

        quotas = list(filter(lambda quota: not quota['deleted_at'] and quota[
            'is_late'] == 1, disbursement.quotas))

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
