import uuid
from first import first
from app.core.common.utils import get_now
from app.core.common.helpers import get_base_records
from app.core.common.infraestructure.utils import (
    number_luhn,
    credit_line_utils
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditLineSqlQuerySet,
    ProductsQuerySet
)
from app.core.common.exceptions import (
    ContactNotFound,
    ProductNotFound,
    CreditLineExist,
    InvalidAmount,
    InvalidQuotas,
    CreditLineNotFound,
    UidIncorrect
)

class CreditLineHandler:
    @staticmethod
    def get_line(params, data):
        contact, _, _ = get_base_records(params)
        product_uuid = data.get('product')
        credit_line_uid = data.get('credit_line')
        if not contact:
            raise ContactNotFound
        if product_uuid:
            product = ProductsQuerySet.find({'uuid':product_uuid})
            if not product:
                raise ProductNotFound
            credit_line = CreditLinesQuerySet.check_if_exist(
                {'contact_id':contact['id'],
                'product_id':product['uuid'],
                'deleted_at':None
                })
            if not credit_line:
                raise CreditLineNotFound    
            data = credit_line_utils.to_api(product['uuid'],credit_line)
        elif credit_line_uid:
            if not credit_line_utils.uid_validation(credit_line_uid):
                raise UidIncorrect
            credit_line = CreditLinesQuerySet.get_by_contact_and_line({
                'uid': credit_line_uid,
                'contact_id': contact['id']
            })
            if not credit_line:
                raise CreditLineNotFound
            data = credit_line_utils.to_api(credit_line.product_id,credit_line)
        else:
            credit_lines = CreditLinesQuerySet.get_by_contact({'contact_id': contact['id']})
            if not credit_lines:
                raise CreditLineNotFound
            all_credit_line = {}
            for credit in credit_lines:
                line = credit_line_utils.to_api(credit.product_id,credit)
                key_line = first(line.keys())
                value_line = first(line.values())
                all_credit_line[key_line] = value_line
            data = all_credit_line
        return data

#Max_quotas validation commented, waiting for field assignment in products_model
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