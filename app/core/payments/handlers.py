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
        payment_methods = PaymentRequestSqlQuerySet.find(params)
        return payment_methods

    @staticmethod
    def put_delete_payment_requests(params):
        validate_meta = params.get("validate_meta", None)

        query = {
            "sign": params.get("sign")
        }
        payment_req = PaymentRequestSqlQuerySet.find(query)
        meta_calculator = payment_req.get("meta_calculator", None)
        is_calculated = str(payment_req.get("is_calculated", None))

        if not meta_calculator or meta_calculator != "/tmp" and not validate_meta:
            return "payment request cannot be deleted"

        if is_calculated != "0" and not validate_meta:
            return "payment request cannot be deleted is_calculated :{}".format(
                is_calculated
            )
        PaymentRequestSqlQuerySet.delete(query)
        return "payment request was removed"

    @staticmethod
    def put_delete_payments(params):
        validate_meta = params.get("validate_meta", None)

        query = {
            "uuid": params.get("uuid_payment")
        }

        payment = PaymentsQuerySet.find_first(query)

        if not payment:
            return "payment not found"

        meta_calculator = payment.get("meta_calculate", None)
        meta_calculator = None if meta_calculator == 'None' else meta_calculator

        if meta_calculator and meta_calculator != "/tmp" and not validate_meta:
            return "payment cannot be deleted"

        PaymentsQuerySet.delete(query)
        return "payment was removed"
