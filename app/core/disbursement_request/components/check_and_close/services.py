from app.core.disbursement_request.helpers import (
    get_disbursement_payments,
    get_capital_paid
)


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        payments = get_disbursement_payments(disbursement)
        paid_capital = get_capital_paid(payments)

        if disbursement.is_active:
            error = 'can not close disbursement, disbursement: {}, capital paid: {}'.format(
                disbursement.principal,
                paid_capital
            )
            raise RuntimeError(error)

        return disbursement
