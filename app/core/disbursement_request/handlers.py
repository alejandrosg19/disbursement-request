import uuid
import json

from app.core.common.infraestructure.queryset import *
from app.core.common.utils import get_now
from app.core.common.utils import parse_date
from app.core.common.calculate_process import CalculateProcess

def get_base_records(params):
    query = {
        'uuid': params.get('contactId')
    }
    contact = ContactQuerySet.find(query)
    if contact is None:
        raise Exception('contact not found')
    query = {
        'uuid': params.get('productId')
    }
    product = ProductsQuerySet.find(query)
    if product is None:
        raise Exception('product not found')
    return (contact, product)

class DisbursementHandler:
    @staticmethod
    def create_disbursement(params, data):
        contact, product = get_base_records(params)

        # TODO cretiline is associated by product_id but productsAPI
        # doesnt have product id so we need that the service gives
        # an id in order to compare creditline rules.
        # in the meantime create an application

        disbursement_data = {
            'uuid': str(uuid.uuid4()),
            'contact_id': contact['id'],
            'credit_line_id': "soon",
            'policies': "we need that products api give us this key",
            'flow_state': "disbursement-request-init",
            'flow_state_reason': "disbursement request creation",
            'request_date': str(parse_date(data.get('startDate'), True)),
            'plan_start_date': str(parse_date(data.get('startDate'), True)),
            'plan_finish_date': None,
            'quotas': {},
            'calculator_config': {
                'constants': json.loads(product['constants']),
                'period': json.loads(product['period']),
                'output': json.loads(product['output']),
            },
            'contact_bank': {},
            'contact_forms': {},
            'principal': data.get('principalAmount'),
            'periods': data.get('numberOfPeriods'),
            'period_type': json.loads(product['period'])['type'],
            'is_active': 'true',
            'created_at': get_now(),
            'updated_at': get_now(),
            'deleted_at': None
        }

        record = DisbursementQuerySet.save_record(disbursement_data)
        return record

    @staticmethod
    def payment_plan(params, data):
        product = ProductsQuerySet.find({'uuid': params.get('productId')})
        if product is None:
            raise Exception('product not found')

        calculation_steps = ProductsQuerySet.get_calculation_steps(product)

        if calculation_steps is None:
            raise Exception('no rules were set for the product')

        contactUuid = data.get('contactId')
        contact = {}
        if contactUuid is not None:
            contact = ContactQuerySet.find({'uuid': params.get(contactUuid)})
            if contact is None:
                raise Exception('contact not found')
        else:
            contact = {
                'uuid': 0,
                'name': 'paymentPlan'
            }

        # Because at this point the disbursement does not exist in database
        # we need to simulate a disbursement
        start_date = str(parse_date(data.get('startDate'), True))
        application = {
            "item": 0,
            "id": str(uuid.uuid4()),
            "capital": data.get('principalAmount'),
            "date": start_date,
            "periods": data.get('numberOfPeriods')
        }

        response = CalculateProcess(
            contact=contact,
            product=product,
            steps=calculation_steps,
            application=application,
            specific_date=start_date
        )

        return 

