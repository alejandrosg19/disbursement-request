from app.core.common.infraestructure.queryset import (
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet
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
        payment_methods = PaymentRequestSqlQuerySet.find(params)
        return payment_methods

    @staticmethod
    def put_delete_payment_requests(params):
        query = {
            "sign": params.get("sign")
        }
        payment_req = PaymentRequestSqlQuerySet.find(query)
        meta_request = payment_req.get("meta_request", None)
        is_calculated = str(payment_req.get("is_calculated", None))

        if not meta_request or meta_request != "/tmp":
            return "payment request cannot be deleted"

        if is_calculated != "0":
            return "payment request cannot be deleted is_calculated :{}".format(
                is_calculated
            )
        PaymentRequestSqlQuerySet.delete(query)
        return "payment request was removed"
