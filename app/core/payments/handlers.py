from app.core.common.utils import get_now
from app.core.common.infraestructure.queryset import (
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet,
    PaymentsQuerySet
)


class PaymentsHandler:
    @staticmethod
    def get_payment_methods():
        payment_methods = PaymentMethodsSqlQuerySet.return_all_data()

        resume_payment_methods = [
            {
                "uuid": pay_method['uuid'],
                "nombre": pay_method['name']
            }
            for pay_method in payment_methods]

        return resume_payment_methods

    @staticmethod
    def get_payment_requests(params):
        payment_requests = PaymentRequestSqlQuerySet.find_by_query(params)
        if payment_requests:
            date = get_now()
            payments = PaymentsQuerySet.find(
                date,
                {"payment_request_id": payment_requests["id"]})
            payment_requests["payments"] = payments
        return payment_requests

    @staticmethod
    def put_delete_payment_requests(params):

        query = {
            "sign": params.get("sign")
        }
        payment_req = PaymentRequestSqlQuerySet.find_by_query(query)

        if not payment_req:
            return "payment_req not found"

        meta_calculator = payment_req.get("meta_calculator", None)
        is_calculated = str(payment_req.get("is_calculated", None))

        if not meta_calculator or meta_calculator != "/tmp":
            return "payment request cannot be deleted"

        if is_calculated != "0":
            return "payment request cannot be deleted is_calculated :{}".format(
                is_calculated
            )
        if not payment_req:
            return "payment_req not found"

        query_payments = {
            "payment_request_id": payment_req.get("id")
        }
        date = get_now()
        payments = PaymentsQuerySet.find(date, query_payments)

        for pay in payments:
            query_pay = {
                "uuid": pay.get("uuid", None)
            }
            PaymentsQuerySet.delete(query_pay)

        payment_req_to_delete = PaymentRequestSqlQuerySet.find(query)
        if payment_req_to_delete:
            PaymentRequestSqlQuerySet.delete(query)
        return "payment request was removed"

    @staticmethod
    def put_delete_payments(params):
        uuid = params.get("uuid", None)

        if not uuid:
            return "return requered uuid"

        query_pay = {
            "uuid": uuid
        }
        PaymentsQuerySet.delete(query_pay)

        return f"pay {uuid} deleted"
