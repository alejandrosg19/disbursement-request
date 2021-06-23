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


@shared_task
def testing():
    print('nothing')


@shared_task
def listen_incoming_create_credit_line():
    messages = SQSServiceProvider.receive_message(
        queue_url="",  # cola credit_line
        max_number_of_messages=10,
        wait_time_seconds=1
        )

    if 'Messages' not in messages.keys():
        testing.delay()
        return

    for message in messages['Messages']:
        body_message = message['Body']
        receipt_handle = message['ReceiptHandle']
        create_credit_line.delay(
            body_message, receipt_handle,
            ""  # cola credit_line
            )


@shared_task
def create_credit_line(
        body_message,
        receipt_handle,
        incoming_payment_queue
        ):
    # hard code replace tail ----------------------------------------
    body_message = {
        "contact": {
            "document": {
                "number": "123456",
                "date_type": "tipo de documento"
            }
        },
        "approve_amount": 500000,
        "product": "b3f5c7ac-3482-41f6-a997-e89f3e1a9726",
        "installments": 3,
        "code": "credit_request"
    }
    data = body_message
    contact = ContactsModelQuerySet.find({"doc_nro": data["contact"]
                                          ["document"]["number"]})
    if not contact:
        contact = create_contact(data["contact"]["document"])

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
    data_response = CreditLineHandler.create(params, data_create_line)
    # SQSServiceProvider.delete_message(incoming_payment_queue, receipt_handle)


def create_contact(contact_details: dict):
    data = {
        "uuid": str(uuid.uuid4()),
        "general_doc_type_id": None,
        "doc_nro": int(contact_details["number"]),
        "email": None,
        "name": None,
        "genre": None,
        "deleted_at": None
    }
    save_record = ContactsModelQuerySet.save_record(data)
    return format_mongo_object(save_record)
