import json
from celery import shared_task
from sentry_sdk import capture_message
from app.core.common.infraestructure.queryset import (
    PaymentRequestSqlQuerySet, PaymentsQuerySet, CreditLinesQuerySet, LogsQuerySet
)
from config import logger
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
)
from app.core.payments.event_notification import EventNotification
from config.settings import PAYMENTS_INBOUND_QUEUE
from app.core.payments.payment_handler import PaymentHandler
from app.core.payments.store_payment import StorePayment
from app.core.payments.release_capital import ReleaseCapital
from app.core.disbursement_request.handlers import DisbursementHandler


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
    EventNotification.notify_billing_payment(payment_request_id)
    DisbursementHandler.clean_data_of_line_in_redis(credit_line_id)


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
    try:
        logger.info("Ejecutando repair_payments")
        date = "2022-08-02"
        query = {
            "date_from": "{} {}".format(date, "00:00:00"),
            "date_to": "{} {}".format(date, "23:59:59")
        }
        info_to_return = []
        full_data_to_update = {}

        pay_requests = PaymentRequestSqlQuerySet.find_all_by_query_date(query)
        payments_to_delete = []
        for pay_request in pay_requests:
            payments = PaymentsQuerySet.find_all(
                {"payment_request_id": pay_request.id})

            if len(payments) > 1:
                origin_payment = payments[0]
                full_data_to_update["payment_request_to_update"] = pay_request.id

                amount_to_return = 0
                for pay in payments:
                    if pay["id"] != origin_payment["id"]:
                        amount_to_return += float(pay["applied_amount"])
                        payments_to_delete.append(pay)

                full_data_to_update["amount_to_return"] = amount_to_return
                full_data_to_update["payments_to_delete"] = payments_to_delete

                credit_line = CreditLinesQuerySet.find(
                    {"id": pay_request.credit_line_id})
                balance = credit_line.balance

                full_data_to_update["credit_line"] = str(credit_line.id)
                full_data_to_update["credit_line_balance"] = balance
                full_data_to_update["credit_line_balance_update"] = float(
                    balance) + float(amount_to_return)

                # Find pay request to procees again

                pay_request_to_process_again = []
                query_payments_request_to_update = {
                    "is_calculated": True,
                    "credit_line_id": pay_request.credit_line_id
                }
                payments_request_to_calculate_again = PaymentRequestSqlQuerySet.find_all_by_query(
                    query_payments_request_to_update)

                for payment_request_to_calculate_again in payments_request_to_calculate_again:

                    payments_validate_exist = PaymentsQuerySet.find_all({
                        "payment_request_id": payment_request_to_calculate_again.id
                    })

                    # Only procees again if not have paymeents
                    if not payments_validate_exist:
                        query_pay_request_to_update = {
                            "id": payment_request_to_calculate_again.id}
                        data_to_update = {
                            "is_calculated": False,
                            "processed_at": None,
                            "updated_at": None
                        }

                        # TODO update payrequest
                        pay_request_to_process_again.append({
                            str(payment_request_to_calculate_again.id): data_to_update
                        })
                        full_data_to_update[
                            "payments_request_to_procees_again"] = pay_request_to_process_again

                if full_data_to_update:
                    info_to_return.append(full_data_to_update)
                full_data_to_update = {}
        LogsQuerySet.save_record({
            "data_info": info_to_return
        })
        logger.info("Finalizando repair_payments")
    except Exception as e:
        logger.info("ERROR {}".format(e))
