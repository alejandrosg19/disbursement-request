import uuid
from app.core.common.utils import get_now
from app.core.common.helpers import get_base_records
from app.core.common.infraestructure.utils import number_luhn
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditLineSqlQuerySet
)
from app.core.common.exceptions import (
    CreditLineExist,
    InvalidAmount,
    InvalidQuotas
)

#Max_quotas validation commented, waiting for field assignment in products_model
class CreditLineHandler:
    @staticmethod
    def create(params, data):
        contact, product, _ = get_base_records(params)
        credit_line = CreditLinesQuerySet.check_if_exist(
            {'contact_id':contact['id'],
            'product_id':product['uuid'],
            'deleted_at':None
            })
        if credit_line:
            raise CreditLineExist
        if not (int(data.get('amount')) >= product['min_loan_value'] and int(data.get('amount')) <= product['max_loan_value']):
            raise InvalidAmount
        '''if not int(data.get('max_quotas_allowed')) in range(1,product['max_quotas']):
            raise InvalidQuotas'''
        uids_sql = CreditLineSqlQuerySet.filter_records({'is_active':1},{'uid'})
        uids_mongo = CreditLinesQuerySet.filter_records({'is_active':True},{'uid'})
        uids = uids_sql+uids_mongo
        uid=number_luhn.get_number(101,uids)
        disbursement_data = {
            'uuid': str(uuid.uuid4()),
            'uid': uid,
            'contact_id': contact['id'],
            'product_id': product['uuid'],
            'is_active': True,
            'is_blocked': False,
            'state' : 'allowed',
            'blocked_reason': 'None',
            'payment_day': 'comes from products',
            'base': data.get('amount'),
            'amount_allowed': data.get('amount'),
            'amount_enabled': data.get('amount'),
            'max_quotas_allowed': data.get('max_quotas_allowed'),
            'created_at': get_now(),
            'updated_at': get_now(),
            'deleted_at': None
        }
        record = CreditLinesQuerySet.save_record(disbursement_data)
        return record