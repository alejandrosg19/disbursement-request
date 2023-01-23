import json
from celery import shared_task
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    PaymentRequestSqlQuerySet,
)
from app.core.products.purchase.process import PurchaseProcess
from config import logger
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from config.settings import PAYMENTS_INBOUND_QUEUE
from app.core.payments.payment_handler import PaymentHandler
from app.core.payments.store_payment import StorePayment
from app.core.payments.release_capital import ReleaseCapital
from app.core.disbursement_request.handlers import DisbursementHandler


@shared_task
def check_unprocessed_payments():
    # TODO delete, only fto waldos SG
    return
    records = PaymentRequestSqlQuerySet.get_unprocessed_payments()
    logger.info("PAGOS TOTALES A PROCESAR: {}".format(len(records)))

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
        message = (f"pay_req_id {payment_request_id} "
                   " No fue procesado")
        logger.info(message)
        return

    if not PaymentRequestSqlQuerySet.find({
        "id": pay_req_id,
        "is_calculated": True,
    }):
        message = (f"pay_req_id {pay_req_id} has not been processed"
                   " yet, ReleaseCapital cannot be run")
        logger.info(message)
        return

    release_capital = ReleaseCapital()
    release_capital.execute(credit_line_id)

    DisbursementHandler.clean_data_of_line_in_redis(credit_line_id)
    credit_line = CreditLinesQuerySet.find({'id': credit_line_id})
    PurchaseProcess.get_info(credit_line.uid)


@shared_task
def testing():
    print('nothing')


@shared_task
def listen_incoming_payments():
    if not PAYMENTS_INBOUND_QUEUE:
        return
    messages = SQSServiceProvider.receive_message(
        queue_url=PAYMENTS_INBOUND_QUEUE,
        max_number_of_messages=10,
        wait_time_seconds=1
    )

    logger.info("1. Escuchando listen_incoming_payments")
    if 'Messages' not in messages.keys():
        return

    logger.info("2. Pagos por almacenar")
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
    logger.info("Procesando pago: {} ".format(message))
    try:
        PaymentHandler.run(message)
    finally:
        SQSServiceProvider.delete_message(
            incoming_payment_queue,
            receipt_handle
        )


@shared_task
def repair_payments():
    pass  # NOSONAR
