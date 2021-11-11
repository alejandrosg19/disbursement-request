from app.core.disbursement_request.helpers import (
    get_disbursement_payments,
    get_capital_paid
)
from app.core.disbursement_request.components.return_capital.services import (
    Service as return_capital
)


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        credit_line = return_capital.get_credit_line(disbursement.credit_line_id)
        payments = get_disbursement_payments(disbursement)
        paid_capital = get_capital_paid(payments)

        # TODO difference value approved by product, pending to be defined
        balance_tolerance_value = 100

        balance = disbursement.principal - paid_capital

        if balance <= balance_tolerance_value:
            return_capital.close_disbursement(disbursement)

        return_capital.update_credit_line(credit_line, disbursement)

        return disbursement
