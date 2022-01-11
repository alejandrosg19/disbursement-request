import json
from celery import shared_task
from app.core.common.infraestructure.queryset import PaymentRequestSqlQuerySet
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from app.core.payments.event_notification import EventNotification
from config.settings import PAYMENTS_INBOUND_QUEUE
from app.core.payments.payment_handler import PaymentHandler
from app.core.payments.store_payment import StorePayment
from app.core.payments.release_capital import ReleaseCapital


@shared_task
def check_unprocessed_payments():
    records = PaymentRequestSqlQuerySet.get_unprocessed_payments()
    if not records:
        return
    for record in records:
        payment_request_id = record['id']
        credit_line_id = record['credit_line_id']
        print(f"{payment_request_id}: {credit_line_id}")
        process_payments.delay(payment_request_id, credit_line_id)


@shared_task
def process_payments(payment_request_id, credit_line_id):
    store_payment = StorePayment()
    payReqId = store_payment.run(payment_request_id)

    if not payReqId:
        print('it is no necessary to release capital')
        return

    release_capital = ReleaseCapital()
    release_capital.execute(credit_line_id)

    EventNotification.notify_billing_payment(payment_request_id)


@shared_task
def testing():
    print('nothing')


@shared_task
def listen_incoming_payments():
    messages = SQSServiceProvider.receive_message(
        queue_url=PAYMENTS_INBOUND_QUEUE,
        max_number_of_messages=10,
        wait_time_seconds=1
    )

    if 'Messages' not in messages.keys():
        print('no messages from incoming payments')
        return

    for message in messages['Messages']:
        body_message = json.loads(message['Body'])
        receipt_handle = message['ReceiptHandle']
        store_incoming_payment_request.delay(
            body_message, receipt_handle,
            PAYMENTS_INBOUND_QUEUE
        )


@shared_task
def store_incoming_payment_request(
        body_message,
        receipt_handle,
        incoming_payment_queue
):
    message = json.loads(body_message['Message'])
    try:
        PaymentHandler.run(message)
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )
