from app.core.common.utils import get_now, as_dict, is_valid_uuid
from app.core.payments.event_notification import EventNotification
from app.core.common.enums import DisbursementStatus, ReferenceTypes
from app.core.disbursement_request.handlers import DisbursementHandler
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
        payments_requests = PaymentRequestSqlQuerySet.find_all_by_query(params)
        if payments_requests:
            list_payments_request = []
            for payment in payments_requests:
                payment = as_dict(payment)
                date = get_now()
                total_payments = PaymentsQuerySet.find(
                    date,
                    {"payment_request_id": payment["id"]})
                payment["payments"] = total_payments
                list_payments_request.append(payment)
        return list_payments_request

    @staticmethod
    def get_payment_by_reference(params):
        query = {}
        payment_reference = params.get('paymentReference', None)

        if is_valid_uuid(payment_reference):
            query["uuid"] = payment_reference
        else:
            query["id"] = payment_reference

        payment = PaymentsQuerySet.find_first(query)

        if not payment:
            raise PaymentNotFound(f"payment reference: {payment_reference}")

        disbursement = DisbursementQuerySet.find({'id': payment['disbursement_id']})
        list_payment = DisbursementHandler.format_payments([payment], [disbursement])

        return list_payment[0]

    @staticmethod
    def put_delete_payment_requests(params):

        query = {
            "sign": params.get("sign")
        }
        payment_req = PaymentRequestSqlQuerySet.find_by_query(query)

        if not payment_req:
            return "payment_req not found"

        """  meta_calculator = payment_req.get("meta_calculator", None)
        is_calculated = str(payment_req.get("is_calculated", None))

        if not meta_calculator or meta_calculator != "/tmp":
            return "payment request cannot be deleted"

        if is_calculated != "0":
            return "payment request cannot be deleted is_calculated :{}".format(
               is_calculated
            ) """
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
        only_send_credit_note = params.get(
            "only_send_credit_note", False)

        if not uuid:
            return "return requered uuid"

        query_pay = {"uuid": uuid}

        payment = PaymentsQuerySet.find_first(query_pay)

        if not payment:
            raise PaymentNotFound(f"uuid payment: {uuid}")

        last_payment = PaymentsQuerySet.find_all(
            {'disbursement_id': payment.get('disbursement_id')})[-1]

        if payment.get('id') != last_payment.get(
                'id') and not only_send_credit_note:
            raise AmortizedPaymentAlreadyExists

        capital_return = float(payment.get('capital'))
        disbursement = DisbursementQuerySet.find(
            {'id': payment.get('disbursement_id')})
        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement.credit_line_id})

        if not only_send_credit_note:
            DisbursementHandler.take_amount_from_enabled(
                credit_line, capital_return)

            if disbursement.flow_state == DisbursementStatus.PAID.value:
                DisbursementQuerySet.update(
                    {"uuid": disbursement.uuid},
                    {"flow_state": DisbursementStatus.DISBURSED.value,
                     "is_active": True,
                     "closed_at": None,
                     "flow_state_reason": ""})

            PaymentsQuerySet.delete(query_pay)

        EventNotification.notify_billing_credit_note(
            disbursement=disbursement,
            last_payments=payment,
            reference_type=ReferenceTypes.PAYMENT
        )
        return f"pay {uuid} deleted flag: {only_send_credit_note}"
