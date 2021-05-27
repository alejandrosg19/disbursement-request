from config.settings import PAYMENTS_INBOUND_QUEUE
from app.core.common.infraestructure.queryset import PaymentRequestSqlQuerySet
from app.core.common.infraestructure.sqs_service_provider import (
    SQSServiceProvider
    )
from app.core.common.tasks import (
    process_payments,
    store_incoming_payment_request,
    testing
)


class PaymentProcess:
    # @staticmethod
    # def execute():
    #     records = PaymentRequestSqlQuerySet.get_unprocessed_payments()
    #     if not records:
    #         return

    #     for record in records:
    #         payment_request_id = record['id']
    #         credit_line_id = record['credit_line_id']
    #         process_payments.delay(payment_request_id, credit_line_id)

    # @staticmethod
    # def listen_incoming_payments():
    #     messages = SQSServiceProvider.receive_message(
    #         queue_url=PAYMENTS_INBOUND_QUEUE,
    #         max_number_of_messages=10,
    #         wait_time_seconds=1
    #         )

    #     if 'Messages' not in messages.keys():
    #         # print('No incoming messages')
    #         testing.delay()
    #         return

    #     for message in messages['Messages']:
    #         body_message = message['Body']
    #         receipt_handle = message['ReceiptHandle']
    #         store_incoming_payment_request.delay(
    #             body_message,
    #             receipt_handle,
    #             PAYMENTS_INBOUND_QUEUE
    #             )
