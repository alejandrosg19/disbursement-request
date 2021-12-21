from app.core.disbursement_request.helpers import (
    get_disbursement_payments,
    get_capital_paid
)
from app.core.common.infraestructure.queryset import PaymentsQuerySet


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')

        query_payments = {
            'disbursement_id': str(disbursement.id)
        }
        payments = PaymentsQuerySet.find_all(query_payments, not_order=True)
        paid_capital = get_capital_paid(payments)

        if disbursement.is_active:
            error = 'can not close disbursement, disbursement: {}, capital paid: {}'.format(
                disbursement.principal,
                paid_capital
            )
            raise RuntimeError(error)

        return disbursement
