from config.settings import CREDIT_lINE_CREATION_QUEUE
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from app.core.common.infraestructure.queryset import (
    ContactsModelQuerySet
)
# from config.settings import # path cola credit_line
from app.core.credit_line.handlers import CreditLineHandler
from celery import shared_task
from app.core.common.utils import format_mongo_object
import uuid
import json


@shared_task
def testing():
    print('nothing')


@shared_task
def listen_incoming_create_credit_line():
    messages = SQSServiceProvider.receive_message(
        queue_url=CREDIT_lINE_CREATION_QUEUE,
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
            CREDIT_lINE_CREATION_QUEUE
            )


@shared_task
def create_credit_line(
        body_message,
        receipt_handle,
        incoming_payment_queue
        ):
    # hard code replace tail ----------------------------------------
    # body_message = {
    #     "contact": {
    #         "document": {
    #             "number": "123456",
    #             "data_type": "tipo de documento"
    #         }
    #     },
    #     "approve_amount": 500000,
    #     "product": "b3f5c7ac-3482-41f6-a997-e89f3e1a9726",
    #     "installments": 3,
    #     "code": "credit_request"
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
            'code': data["code"]
        }
        CreditLineHandler.create(params, data_create_line)
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )


def create_contact(contact_details: dict):
    data = {
        "uuid": str(uuid.uuid4()),
        "document": int(contact_details["number"]),
        "document_type": contact_details["data_type"],
        "nationality": "N/A"
    }
    save_record = ContactsModelQuerySet.save_record(data)
    return format_mongo_object(save_record)
