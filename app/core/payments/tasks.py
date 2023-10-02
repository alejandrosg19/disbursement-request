import json
from config import logger
from celery import shared_task
from app.core.common.utils import get_now
from config.settings import PAYMENTS_INBOUND_QUEUE
from app.core.payments.store_payment import StorePayment
from app.core.payments.payment_handler import PaymentHandler
from app.core.payments.release_capital import ReleaseCapital
from app.core.products.purchase.process import PurchaseProcess
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.enums import ReleaseCapital as EnumReleaseCapital
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    PaymentRequestSqlQuerySet,
    ReleaseCapitalQuerySet
)
from app.core.payments.handling_exceptions import (
    handle_exceptions_process_payments
)
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)


@shared_task
def check_unprocessed_payments():
    records = PaymentRequestSqlQuerySet.get_unprocessed_payments()
    logger.info("PAGOS TOTALES A PROCESAR: {}".format(len(records)))

    if not records:
        return
    for record in records:
        payment_request_id = record['id']
        credit_line_id = record['credit_line_id']
        process_payments.delay(payment_request_id, credit_line_id)


@shared_task(queue="payments-queue")
@handle_exceptions_process_payments
def process_payments(payment_request_id, credit_line_id):
    store_payment = StorePayment()
    pay_req_id = store_payment.run(payment_request_id)
    ReleaseCapitalQuerySet.save_record({
        'created': get_now(),
        'credit_line_id': credit_line_id,
        'status': EnumReleaseCapital.PENDING.value
    })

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


@shared_task
def release_capital_after_payment():
    credit_line_to_process = ReleaseCapitalQuerySet.find_all(
        {'status': EnumReleaseCapital.PENDING.value})

    release_capital = ReleaseCapital()
    for line in credit_line_to_process:
        release_capital.execute(str(line.credit_line_id))
