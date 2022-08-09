import os
from functools import wraps
import logging
import json
from config.settings import AWS
from sentry_sdk import (
    capture_message,
    configure_scope
)
from app.core.common.infraestructure.queryset import (
    PaymentRequestSqlQuerySet,
    PaymentsQuerySet,
    CreditLinesQuerySet
)
from app.core.common.infraestructure.s3_service_provider import (
    S3ServiceProvider
)


def handle_exceptions_notify(function):
    @wraps(function)
    def wrapper(*args, **kw):
        try:
            return function(*args, **kw)
        except Exception as e:
            with configure_scope() as scope:
                scope.set_extra('errors', str(e))
                capture_message(e)
                logging.info(str(e))
                print(e)
    return wrapper


@handle_exceptions_notify
def report_payments():
    date = "2022-08-02"
    print("Procesando reporte, este proceso puede tardar unos minutos...")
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

    file = 'app/core/payments/scripts/payments_reports.json'
    bucket = AWS['disbursement_bucket']

    with open(file, 'w') as f:
        json.dump(info_to_return, f)

    file_path = 'report/payments_reports.json'
    S3ServiceProvider.put_file(file, file_path, bucket)
    link = S3ServiceProvider.get_link(file_path, bucket, 40000)
    print(link)
    logging.info(link)
    os.remove(file)
