import secrets
import importlib
from config import logger
from bson.objectid import ObjectId
from config import Session, settings
from app.core.common.helpers import get_base_records
from app.core.products.purchase.process import PurchaseProcess
from app.core.payments.event_notification import EventNotification
from app.core.common.enums import DisbursementStatus, ReferenceTypes
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.utils import get_now, as_dict, is_valid_uuid, long_date, meta_date, validate_query
from app.core.common.exceptions import (
    CreditLineNotFound,
    PaymentNotFound,
    AmortizedPaymentAlreadyExists,
    QueryNotPermitted,
    TotalPaymentsError
)
from app.core.common.infraestructure.queryset import (
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet,
    CreditLinesQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet
)
from app.core.common.models.mysql import (
    Payments,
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
        list_payments_request = []
        payments_requests = PaymentRequestSqlQuerySet.find_all_by_query(params)
        if payments_requests:
            for payment in payments_requests:
                payment = as_dict(payment)
                payment["amount"] = float(payment["amount"])
                payment["amount_applied"] = float(payment["amount_applied"])
                date = get_now()
                total_payments = PaymentsQuerySet.find(
                    date,
                    {"payment_request_id": payment["id"]},
                    True)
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

        disbursement = DisbursementQuerySet.find(
            {'id': payment['disbursement_id']})
        list_payment = DisbursementHandler.format_payments(
            [payment], [disbursement])

        return list_payment[0] if list_payment else []

    @staticmethod
    def put_delete_payment_requests(params):

        query = {
            "sign": params.get("sign")
        }
        payment_req = PaymentRequestSqlQuerySet.find(query)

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

    @staticmethod
    def re_amortization_payments(params):
        amortization_request = params.get('amortization')
        is_amortized = params.get('is_amortized', False)
        base_payments = {}

        # Choosing the oldest payment of each disbursement if you send more
        # than one payment per disbursement
        for amortization in amortization_request:
            disbursement = list(amortization)[0]
            value_request = amortization[disbursement]

            if disbursement not in list(base_payments):
                base_payments[disbursement] = value_request
                continue

            value_data = base_payments[disbursement]
            base_payments[disbursement] = (value_request
                                           if value_request < value_data
                                           else value_data)

        # Creating the body of the payments to be amortized
        data_to_amortized = []
        session = Session()
        for uid_disbursement, id_pay in base_payments.items():
            _, _, disbursement = get_base_records(
                {"disbursedId": uid_disbursement})
            _, product, _ = get_base_records(
                {"productId": disbursement.product_id})

            payments_to_delete = session.query(Payments).filter(
                Payments.disbursement_id == str(disbursement.id),
                Payments.id >= id_pay,
                Payments.deleted_at.is_(None)).all()

            total_value_return = sum(float(as_dict(pay)["capital"])
                                     for pay in payments_to_delete)

            payments_to_amortize = PaymentsHandler.creation_data_for_payments(
                payments_to_delete)

            credit_line = CreditLinesQuerySet.find({
                "id": ObjectId(disbursement.credit_line_id)
            })
            if not credit_line:
                raise CreditLineNotFound

            amount_enabled = float(credit_line.amount_enabled)
            disbursement_payments = {
                uid_disbursement: {
                    "payment_base_eliminated": id_pay,
                    "payments_to_amortize": payments_to_amortize,
                    "total_value_return": total_value_return,
                    "credit_allowed": amount_enabled
                }
            }

            data_to_amortized.append(disbursement_payments)
            if not is_amortized:
                continue

            if total_value_return > amount_enabled:
                raise TotalPaymentsError(amount_enabled, total_value_return)
            # Updating disbursement quotas and payment plan_______________
            PaymentsHandler.run_standalone_component(
                component="create_quotas",
                data={
                    "disbursement": disbursement,
                    "data": {"startDate": meta_date(disbursement['plan_start_date'], True)},
                    "product": product,
                    "params": ["validate_quotas"]
                }
            )

            # Amortization payments_______________________________________
            PaymentsHandler.deletion_and_creation_of_new_payments(
                payments_to_delete, payments_to_amortize)

        session.close()
        return {
            "made_amortization": is_amortized,
            "data": data_to_amortized
        }

    @staticmethod
    def creation_data_for_payments(payments: list) -> list:
        list_data_payments = []
        payment_request = {}
        payment_method = {}

        for pay in payments:
            dict_pay = as_dict(pay)
            reference = secrets.randbelow(10000000 - 100000 + 1) + 100000

            payment_request = PaymentRequestSqlQuerySet.find(
                {"id": dict_pay['payment_request_id']})
            payment_method = PaymentMethodsSqlQuerySet.find(
                {"id": payment_request['payment_method_id']})

            data_info = ("Re amorization payments: \n\n" + "Payment:"
                         "{}\nPayment Request: {}\nPayment Method: {}").format(
                dict_pay,
                payment_request,
                payment_method
            )
            logger.info(data_info)

            data_for_pay = {
                "date": long_date(dict_pay['date_at']),
                "amount": dict_pay['original_amount'],
                "reference": reference,
                "is_debit": 'true',
                "provider_id": payment_method['uuid'],
                "credit_reference": payment_request['credit_line_id'],
                "disbursement_id": dict_pay['disbursement_id']
            }
            list_data_payments.append(data_for_pay)

        return list_data_payments

    @staticmethod
    def run_standalone_component(component: str, data: dict):
        service_location = settings.DISBURSEMENTS_COMPONENTS.format(
            component)
        module = importlib.import_module(service_location)
        try:
            getattr(module, 'Service').run(**data)
        except Exception as error:
            data_error = "Error in run_standalone_component, component: {}, data: {}, error: {}".format(
                component,
                data,
                error
            )
            logger.error(str(data_error))

    @staticmethod
    def deletion_and_creation_of_new_payments(payments_to_delete: list, payments_to_amortize: dict):
        # Eliminated payments__________________________________
        for pay in reversed(payments_to_delete):
            PaymentsHandler.put_delete_payments(
                params={"uuid": pay.uuid}
            )

            payments_for_request = PaymentsQuerySet.find_all({
                "payment_request_id": pay.payment_request_id
            })

            if payments_for_request:
                continue

            payment_request = PaymentRequestSqlQuerySet.find({
                "id": pay.payment_request_id
            })
            PaymentsHandler.put_delete_payment_requests(
                params={"sign": payment_request['sign']}
            )
        # Create payments_____________________________________
        for pay_to_amortize in payments_to_amortize:
            PurchaseProcess.make_payment(pay_to_amortize)

    @staticmethod
    def update_payment(request: dict):
        pay_id = request.get("pay_id")
        query = {
            "id": pay_id
        }
        pay = PaymentsQuerySet.find_all(query)
        if not pay:
            return f"Pay {pay_id} not found"
        data = {
            "capital": request.get("capital")
        }

        _ = PaymentsQuerySet.update(query, data)
        return f"Pay id {pay_id} updated"

    @staticmethod
    def query_payments(request: dict):
        query = request.get('query', '')
        query_allowed = validate_query(
            query,
            settings.EXPRESSIONS_OPERATIONS_IN_DB_ALLOWED.get('mysql'),
            settings.EXPRESSIONS_OPERATIONS_IN_DB_NOT_ALLOWED.get('mysql')
        )

        if not query_allowed:
            raise QueryNotPermitted

        result = PaymentRequestSqlQuerySet.execute_query(query)

        return result
