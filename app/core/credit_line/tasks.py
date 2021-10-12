import uuid
import json
from celery import shared_task
from app.core.common.utils import get_now
from app.core.common.utils import format_mongo_object
from config.settings import CREDIT_LINE_CREATION_QUEUE
from app.core.credit_line.handlers import CreditLineHandler
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from app.core.common.infraestructure.queryset import (
    ContactsModelQuerySet,
    CreditLinesQuerySet,
    CreditRequestQuerySet
)


@shared_task
def testing():
    print('nothing')


@shared_task
def listen_incoming_create_credit_line():
    messages = SQSServiceProvider.receive_message(
        queue_url=CREDIT_LINE_CREATION_QUEUE,
        max_number_of_messages=10,
        wait_time_seconds=1
    )

    if 'Messages' not in messages.keys():
        print('no messages from credit line')
        return

    for message in messages['Messages']:
        body_message = json.loads(message['Body'])
        receipt_handle = message['ReceiptHandle']
        create_credit_line.delay(
            body_message,
            receipt_handle,
            CREDIT_LINE_CREATION_QUEUE
        )


@shared_task
def create_credit_line(
        body_message,
        receipt_handle,
        incoming_payment_queue
):
    # hard code replace tail ----------------------------------------
    # body_message = {
    #    'Message': {
    #        "contact": {
    #            "document": {
    #                "number": "123456",
    #                "data_type": "tipo de documento"
    #            }
    #        },
    #        "approve_amount": 500000,
    #        "product": "b3f5c7ac-3482-41f6-a997-e89f3e1a9726",
    #        "installments": 3,
    #        "credit_request_id": "529943761"
    #    }
    # }
    data = json.loads(body_message['Message'])
    contact_details = data["contact"]["document"]
    try:
        search_query = {
            "document": contact_details["number"],
            "document_type": contact_details["data_type"]
        }
        contact = ContactsModelQuerySet.find(search_query)
        if not contact:
            contact = create_contact(contact_details)

        filters = {
            "is_active": True
        }
        params = {
            'contactId': contact["uuid"],
            'productId': data["product"],
            'filters': filters
        }
        data_create_line = {
            'amount': data["approve_amount"],
            'max_quotas_allowed': data["installments"],
            'credit_request_id': data.get('credit_request_id', None),
        }
        credit_line_id = CreditLineHandler.create(params, data_create_line)
        run_automatic_transitions(credit_line_id)
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )


def create_contact(contact_details: dict) -> dict:
    data = {
        "uuid": str(uuid.uuid4()),
        "document": int(contact_details["number"]),
        "document_type": contact_details["data_type"],
        "name": "",
        "nationality": "N/A"
    }
    save_record = ContactsModelQuerySet.save_record(data)
    return format_mongo_object(save_record)


def run_automatic_transitions(credit_line_id: dict):
    credit_line = CreditLinesQuerySet.find({'uid': credit_line_id['uid']})
    credit_request = CreditRequestQuerySet.find(
        {'code': credit_line.credit_request_id})
    credit_request = (format_mongo_object(credit_request)
                      if credit_request else [])

    if not (credit_request and 'automatic_transitions'
            in credit_request['product_config']):
        return

    disbursement = create_disbursed(credit_line)
    automatic_transitions = get_transitions(credit_line.credit_request_id)

    params = {
        'contactId': credit_line.contact_id,
        'disbursedId': list(disbursement.keys())[0],
        'state': ''
    }
    data = {
        'startDate': get_now(True),
    }

    for transition in automatic_transitions:
        params['state'] = transition['to']
        DisbursementHandler.change_state(params, data)


def create_disbursed(credit_line: object) -> dict:
    params_create_disbursement = {
        'contactId': credit_line.contact_id,
        'productId': credit_line.product_id
    }
    data_create_disbursement = {
        "principalAmount": credit_line.amount_allowed,
        "numberOfPeriods": credit_line.max_quotas_allowed,
        "startDate": get_now(),
    }

    disbursement = DisbursementHandler.create_disbursement(
        params_create_disbursement, data_create_disbursement)

    return disbursement


def get_transitions(credit_request_id: str) -> dict:
    credit_request = CreditRequestQuerySet.find({'code': credit_request_id})
    automatic_transitions = {}

    if credit_request:
        automatic_transitions = credit_request \
            .product_config['automatic_transitions']
    else:

        # Simulated test of automatic transitions in case the
        # credit_request model does not exist________________

        automatic_transitions = [
            {
                "from": "request-init",
                "to": "request-ready-to-disburse"
            },
            {
                "from": "request-ready-to-disburse",
                "to": "request-disbursed"
            }
        ]

    return automatic_transitions
