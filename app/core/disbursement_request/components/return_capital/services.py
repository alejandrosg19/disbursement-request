import math
from app.core.common.utils import format_mongo_object, get_now
from app.core.common.enums import CreditLineStatus, DisbursementStatus
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    ProductsQuerySet,
    DisbursementQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        # data = kwargs.get('data')
        credit_line = Service.get_credit_line(disbursement.credit_line_id)
        disbursement = Service.close_disbursement(disbursement)
        Service.update_credit_line(credit_line, disbursement)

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
            'flow_state': DisbursementStatus.PAID.value,
            'is_active': False,
            'updated_at': get_now(),
            'deleted_at': get_now()
        }

        return DisbursementQuerySet.update(record, data_to_update)

    @staticmethod
    def update_credit_line(credit_line: dict, disbursement: object):
        amount_enabled = credit_line['amount_enabled'] + disbursement.principal
        balance = credit_line['balance'] - disbursement.principal

        record_credit_line = {
            'id': credit_line.id
        }
        update_credit_line = {
            'balance': math.ceil(balance)
        }
        # ordinary credit line validation according to the product
        product = ProductsQuerySet.find({'uuid': credit_line.product_id})
        product = format_mongo_object(product)
        data = ProductsQuerySet.get_calculation_config(product)
        if data["ordinary_credit"]:
            if balance == 0:
                update_credit_line['state'] = CreditLineStatus.REJECTED.value
                update_credit_line['is_active'] = False
                update_credit_line['deleted_at'] = get_now()
        else:
            update_credit_line['amount_enabled'] = math.ceil(amount_enabled)
        CreditLinesQuerySet.update(record_credit_line, update_credit_line)
