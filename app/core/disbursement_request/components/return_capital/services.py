import math
from app.core.common.utils import get_now
from app.core.disbursement_request.helpers import (
    check_ordinary_or_rotative_credit
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    ProductsQuerySet,
    DisbursementQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        data = kwargs.get('data', {})
        disbursement = kwargs.get('disbursement')
        credit_line = Service.get_credit_line(disbursement.credit_line_id)
        disbursement = Service.close_disbursement(disbursement)
        Service.update_credit_line(credit_line, disbursement, data)

        return disbursement

    @staticmethod
    def get_credit_line(credit_line_id: object) -> object:
        query_credit_line = {
            'id': credit_line_id,
            'deleted_at': None
        }
        credit_line = CreditLinesQuerySet.get_by_line(query_credit_line)

        return credit_line

    @staticmethod
    def close_disbursement(disbursement: object):
        record = {
            'id': disbursement.id
        }
        data_to_update = {
            'is_active': False,
            'closed_at': get_now()
        }

        return DisbursementQuerySet.update(record, data_to_update)

    @staticmethod
    def update_credit_line(credit_line: dict, disbursement: object, data: object):
        action = data.get('action', None)
        amount_enabled = credit_line['amount_enabled'] + float(disbursement.principal)
        balance = credit_line['balance'] - float(disbursement.principal)

        record_credit_line = {
            'id': credit_line.id
        }
        update_credit_line = {
            'balance': math.ceil(balance)
        }
        # ordinary credit line validation according to the product
        product = ProductsQuerySet.find({'uuid': credit_line.product_id})

        update_credit_line = check_ordinary_or_rotative_credit(
            product.allow_capital_reuse,
            balance,
            amount_enabled,
            update_credit_line,
            action
        )

        CreditLinesQuerySet.update(record_credit_line, update_credit_line)
