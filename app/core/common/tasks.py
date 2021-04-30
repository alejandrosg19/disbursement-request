from app.core.common.infraestructure.sqs_service_provider import SQSServiceProvider
from app.core.payments.payment_handler import PaymentHandler
from celery import shared_task

@shared_task
def process_payments(payment_request_id, credit_line_id):
    print(f"{payment_request_id}: {credit_line_id}")
    
@shared_task
def store_incoming_payment_request(body_message, receipt_handle, incoming_payment_queue):
    PaymentHandler.run(body_message)
    SQSServiceProvider.delete_message(incoming_payment_queue, receipt_handle)
    
