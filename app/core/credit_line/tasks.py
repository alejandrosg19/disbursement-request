import uuid
import json
import logging
import traceback
from celery import shared_task
from config.celery import celery_app
from app.core.common.utils import get_now
from app.core.common.utils import format_mongo_object
from config.settings import CREDIT_LINE_CREATION_QUEUE
from sentry_sdk import capture_message, configure_scope
from app.core.credit_line.handlers import CreditLineHandler
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.exceptions import MissingParametersToCreateCreditLine
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from app.core.common.infraestructure.queryset import (
    ContactsModelQuerySet,
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    ProductsQuerySet
)


@celery_app.task()
def testing():
    capture_message('test task')


@shared_task
def listen_incoming_create_credit_line():
    messages = SQSServiceProvider.receive_message(
        queue_url=CREDIT_LINE_CREATION_QUEUE,
        max_number_of_messages=10,
        wait_time_seconds=1
    )
    capture_message("Llega a listen_incoming_create_credit_line: {}".format(messages))

    if 'Messages' not in messages.keys():
        return

    for message in messages['Messages']:
        body_message = json.loads(message['Body'])
        receipt_handle = message['ReceiptHandle']
        testing.delay()
        capture_message("enviando a taks create_credit_line: {}".format(body_message))
        create_credit_line.delay(
            body_message,
            receipt_handle,
            CREDIT_LINE_CREATION_QUEUE
        )


@celery_app.task()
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
    #            }
    #        },
    #        "approve_amount": 500000,
    #        "product": "2647b760-3fa0-4768-a96b-ce8c46a52d8c",
    #        "installments": 3,
    #        "credit_request_id": "529943761"
    #    }
    # }
    capture_message("Llega a task create_credit_line")
    try:
        data = json.loads(body_message['Message'])
        missing_paramater = validate_body(data)

        capture_message("Creacion de line al cliente : {}".format(
            data["contact"]["document"]))

        if missing_paramater:
            raise MissingParametersToCreateCreditLine(missing_paramater)

        contact_details = data["contact"]["document"]
        search_query = {
            "document": contact_details["number"]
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
            'amount': data.get("approve_amount", 0),
            'max_quotas_allowed': data.get("installments", 0),
            'credit_request_id': data.get('credit_request_id', None),
        }
        start_date = data.get('start_date', None)
        credit_line_id = CreditLineHandler.create(params, data_create_line)
        run_automatic_transitions(credit_line_id, start_date=start_date)
    except Exception as e:
        error = 'Line creation bus error: {}'.format(
            e
        )
        with configure_scope() as scope:
            scope.set_extra('errors', str(error))
            scope.set_extra('backtrace', str(traceback.format_exc()))
            scope.set_extra('received data', data)
            capture_message(error)
            logging.error(str(error))
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )


def validate_body(body: dict) -> str:
    params = [
        "contact",
        "approve_amount",
        "product",
        "installments",
        "credit_request_id",
    ]

    missing_paramater = [param for param in params if param not in body]

    if missing_paramater:
        return missing_paramater[0]

    if ("document" not in body["contact"] or "number" not in body[
            "contact"]["document"]):
        return '{"contact": {"document": {"number": "123"}}}'

    return None


def create_contact(contact_details: dict) -> dict:
    data = {
        "uuid": str(uuid.uuid4()),
        "document": contact_details["number"],
        "name": ""
    }
    save_record = ContactsModelQuerySet.save_record(data)
    return format_mongo_object(save_record)


def run_automatic_transitions(credit_line_id: dict, star_date: str = None):
    credit_line = CreditLinesQuerySet.find(
        {'uid': credit_line_id['uid'],
         'is_active': True
         })
    credit_request = CreditRequestQuerySet.find(
        {'code': credit_line.credit_request_id})
    credit_request = (format_mongo_object(credit_request)
                      if credit_request else [])

    product = ProductsQuerySet.find({"uuid": credit_line.product_id})
    if not product:
        return
    valid_status = ["True", "true", 1, "1"]
    valid = getattr(
        product,
        'allow_automatic_transitions_when_create_credit_line',
        False)
    if str(valid) not in valid_status:
        return

    if not (credit_request and 'automatic_transitions' in credit_request[
        'product_config'] and credit_request[
            'product_config']['automatic_transitions']):
        return

    disbursement = create_disbursed(credit_line)
    automatic_transitions = DisbursementHandler.get_transitions(
        credit_line.credit_request_id
    )

    params = {
        'contactId': credit_line.contact_id,
        'disbursedId': list(disbursement.keys())[0],
        'state': ''
    }
    data = {
        'startDate': star_date if star_date else get_now(),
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
