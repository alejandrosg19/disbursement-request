from app.core.common.utils import get_now
from app.core.common.exceptions import (
    PaymentNotFound,
    AmortizedPaymentAlreadyExists
)
from app.core.common.infraestructure.queryset import (
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet,
    CreditLinesQuerySet,
    DisbursementQuerySet,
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

        query_pay = {"uuid": uuid}

        payment = PaymentsQuerySet.find_first(query_pay)

        if not payment:
            raise PaymentNotFound(f"uuid payment: {uuid}")

        last_payment = PaymentsQuerySet.find_all(
            {'disbursement_id': payment.get('disbursement_id')}, True)[0]

        if payment.get('id') != last_payment.get('id'):
            raise AmortizedPaymentAlreadyExists

        capital_return = float(payment.get('capital'))
        disbursement = DisbursementQuerySet.find(
            {'id': payment.get('disbursement_id')})
        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement.credit_line_id})

        query_credit_line = {
            'uid': credit_line.uid
        }
        data_to_update_credit_line = {
            "amount_enabled": float(credit_line.amount_enabled) + capital_return,
            "balance": float(credit_line.balance) - capital_return
        }

        CreditLinesQuerySet.update(
            query_credit_line,
            data_to_update_credit_line
        )

        PaymentsQuerySet.delete(query_pay)

        return f"pay {uuid} deleted"
