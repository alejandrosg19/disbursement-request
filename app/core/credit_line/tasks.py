import uuid
import json
from config import logger
from typing import Union
from celery import shared_task
from app.core.common.utils import get_now
from app.core.common.utils import format_mongo_object
from config.settings import CREDIT_LINE_CREATION_QUEUE
from app.core.credit_line.handlers import CreditLineHandler
from app.core.payments.release_capital import ReleaseCapital
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.exceptions import MissingParametersToCreateCreditLine
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from app.core.common.infraestructure.queryset import (
    ContactsModelQuerySet,
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    ProductsQuerySet,
    DisbursementQuerySet
)


@shared_task
def testing():
    logger.info('test task')


@shared_task
def validate_lines_blocked():
    logger.info('Execute validate_lines_blocked')
    lines_blocked = CreditLinesQuerySet.find_all({
        "is_active": True,
        "is_blocked": True
    })

    if not lines_blocked:
        return

    logger.info(f'Number of lines blocked: {len(lines_blocked)}')
    total_lines_released = []
    release_capital = ReleaseCapital()
    for line in lines_blocked:
        all_quotas = []
        disbursements = DisbursementQuerySet.find_all({
            "credit_line_id": str(line.id),
            "is_active": True
        })

        if not disbursements:
            continue

        [all_quotas.extend(app.quotas) for app in disbursements]

        make_release_capital = True
        for quota in all_quotas:
            if quota.get('is_late') == 1:
                make_release_capital = False

        if make_release_capital:
            total_lines_released.append(line.uid)
            release_capital.execute(str(line.id))

    logger.info("Total lines released: {}\nUID's lines released: {}".format(
        len(total_lines_released),
        total_lines_released
    ))


@shared_task
def listen_incoming_create_credit_line():
    if not CREDIT_LINE_CREATION_QUEUE:
        return
    messages = SQSServiceProvider.receive_message(
        queue_url=CREDIT_LINE_CREATION_QUEUE,
        max_number_of_messages=10,
        wait_time_seconds=1
    )
    logger.info("Escuchanndo lineas")
    if 'Messages' not in messages.keys():
        return
    logger.info("Nueva linea por crear {}".format(messages))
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
    #            }
    #        },
    #        "approve_amount": 500000,
    #        "product": "2647b760-3fa0-4768-a96b-ce8c46a52d8c",
    #        "installments": 3,
    #        "credit_request_id": "529943761"
    #    }
    # }
    data = ""
    credit_line_id = ""
    error = None

    try:
        data = json.loads(body_message['Message'])
        missing_paramater = validate_body(data)

        logger.info("Creacion de line al cliente : {}".format(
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
            'info_credit_request': data.get('credit_request', None),
            'credit_request': data.get('credit_request', None),
        }

        start_date = data.get('start_date', None)
        credit_line_id = CreditLineHandler.create(params, data_create_line)
        run_automatic_transitions(credit_line_id, start_date=start_date)
    except Exception as e:
        error = 'Line creation bus error: {} \nreceived data: {}'.format(
            getattr(e, 'message', repr(e)),
            data
        )
        logger.error(error)
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )
        if error:
            raise RuntimeError(error)

    if not receipt_handle and not incoming_payment_queue:
        return credit_line_id


def validate_body(body: dict) -> Union[str, None]:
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


def run_automatic_transitions(credit_line_id: dict, start_date: str = None):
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
        'startDate': start_date if start_date else get_now(),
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
