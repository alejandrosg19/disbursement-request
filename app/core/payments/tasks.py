import json
import logging
from celery import shared_task
from sentry_sdk import capture_message
from app.core.common.utils import get_now
from app.core.common.infraestructure.queryset import PaymentRequestSqlQuerySet
from app.core.payments.helpers import validate_disbursements_and_save_in_redis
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
    capture_message("Procesando - {} pagos".format(len(records)))
    if not records:
        return
    for record in records:
        payment_request_id = record['id']
        credit_line_id = record['credit_line_id']
        process_payments.delay(payment_request_id, credit_line_id)


@shared_task(queue="payments-queue")
def process_payments(payment_request_id, credit_line_id):
    store_payment = StorePayment()
    pay_req_id = store_payment.run(payment_request_id)
    if not pay_req_id:
        capture_message(
            "it is no necessary to release capital pay_req_id: {}".format(
                pay_req_id
            ))
        return

    if not PaymentRequestSqlQuerySet.find({
        "id": pay_req_id,
        "is_calculated": True,
    }):
        message = (f"pay_req_id {pay_req_id} has not been processed"
                   " yet, ReleaseCapital cannot be run")
        capture_message(message)
        return

    release_capital = ReleaseCapital()
    release_capital.execute(credit_line_id)
    validate_disbursements_and_save_in_redis(credit_line_id)

    EventNotification.notify_billing_payment(payment_request_id)


@shared_task
def testing():
    print('nothing')


@shared_task
def listen_incoming_payments():
    if not PAYMENTS_INBOUND_QUEUE:
        return
    logging.warning('Ejecuentando listen_incoming_paymentst!')
    print("listen_incoming_paymentst")
    messages = SQSServiceProvider.receive_message(
        queue_url=PAYMENTS_INBOUND_QUEUE,
        max_number_of_messages=10,
        wait_time_seconds=1
    )
    capture_message('listen_incoming_payments {}'.format(messages))

    if 'Messages' not in messages.keys():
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
        capture_message(
            "Payment received by bus, date: {}, message: {}".format(
                get_now(),
                message
            )
        )
        PaymentHandler.run(message)
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )
