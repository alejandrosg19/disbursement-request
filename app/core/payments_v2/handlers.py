from app.core.payments_v2.store_payment import StorePayment
from app.core.payments_v2.release_capital import ReleaseCapital
from app.core.payments_v2.helpers import get_info_from_calculator
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.payments.payment_handler import PaymentHandler as PaymentRun
from app.core.common.exceptions import (
    CalculatorVersionNotBelongToLine,
    AmortizedPaymentAlreadyExists,
    PaymentRequestNotFound,
    PaymentsNotFound
)
from app.core.common.helpers import (
    get_calculator_version,
    get_data_for_line,
    get_base_records
)
from app.core.common.utils import (
    format_mongo_object,
    get_now,
    validate_full_date
)
from app.core.payments_v2.exceptions import (
    ErrorReversePayment,
    InvalidFormatDate
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    PaymentRequestSqlQuerySet,
    PaymentsQuerySet,
    StorePreviusDataQuerySet,
    ProductsQuerySet
)
from app.core.common.enums import (
    PurchaseProcessStatusCodeResponse,
    PurchaseProcessStatusResponse,
    VersionsCalculator
)

REVERSE_PAYMENT_REFERENCE = (
    "payment_reference_{}_line_{}")


class PaymentHandler:

    @staticmethod
    def make_payment(data: dict) -> dict:
        """[summary]

        Args:
            data (dict): {
            'date': "%Y-%m-%d %H:%M:%S",
            'amount': 250000,
            'reference': "payment_renference",
            'provider_id': 1,
            'credit_reference': '645724010', #credit_line (uid)
        }
        Returns:
            dict: [description]
        """

        if not validate_full_date(data.get("date", None)):
            raise InvalidFormatDate

        disbursement_id = data.get('disbursement_id', None)
        data['is_debit'] = data.get('is_debit', "false")

        credit_line, disbursements = get_data_for_line(
            data.get("credit_reference", None)
        )

        version_calculator = get_calculator_version(disbursements)

        if version_calculator == VersionsCalculator.DEFAULT.value:
            raise CalculatorVersionNotBelongToLine

        if disbursement_id:
            data["credit_reference"] = disbursement_id

        # Get payment request
        data["payment_processed"] = True
        _, payment_request = PaymentRun.run(data)

        # Store Previous Data
        reference = data.get("reference", None)

        PaymentHandler.store_previous_data(
            credit_line,
            disbursements,
            reference
        )

        # Run Store Payment
        store_payment = StorePayment()
        store_payment.run(payment_request)

        # Run Release Capital
        release_capital = ReleaseCapital()
        release_capital.execute(
            str(credit_line.id),
            store_payment.result_payments
        )
        DisbursementHandler.clean_data_of_line_in_redis(str(credit_line.id))
        contact, _, _ = get_base_records(
            {'contactId': payment_request["contact_id"]})

        credit_line = CreditLinesQuerySet.find({
            'id': payment_request["credit_line_id"],
            'is_active': True
        })
        DisbursementHandler.update_disbursments_quotas(
            store_payment.result_payments
        )
        return {
            'customer_name': contact.get("name", None),
            'credit_reference': credit_line.uid if credit_line else None,
            'balance': (credit_line.amount_enabled if
                        credit_line else None),
            'created_at': (str(credit_line.created_at) if
                           credit_line else None),
            "status": PurchaseProcessStatusResponse.PROCESSING.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
        }

    @staticmethod
    def store_previous_data(credit_line: object,
                            disbursements: list,
                            reference: str):
        """_summary_

        Args:
            credit_line (object): object credit_line
            disbursements (list): list of disbursements
            reference (str): payment reference
        """

        key = REVERSE_PAYMENT_REFERENCE.format(
            reference,
            credit_line.uid)

        list_disbursements = {}

        for disbursement in disbursements:
            list_disbursements[str(disbursement['id'])] = format_mongo_object(
                disbursement)

        save_data = {
            'key': key,
            'created': get_now(),
            'data':  {
                'credit_line': format_mongo_object(credit_line),
                'disbursement': list_disbursements
            }
        }

        StorePreviusDataQuerySet.save_record(save_data)

    @staticmethod
    def payment_reverse(payment_id: str):
        """_summary_

        Args:
            payment_id (str): id of payment

        Raises:
            PaymentRequestNotFound: Not found payment request

        Returns:
            dict
        """
        payment = PaymentHandler.validate_last_payment(payment_id)

        PaymentHandler.reverse_payment_calculator(payment)

        PaymentsQuerySet.delete({'id': payment_id})

        payment_request = PaymentRequestSqlQuerySet.find({
            'id': payment.get('payment_request_id')
        })
        if not payment_request:
            raise PaymentRequestNotFound()

        credit_line = CreditLinesQuerySet.find({
            'id': payment_request.get('credit_line_id')
        })

        key_to_find = REVERSE_PAYMENT_REFERENCE.format(
            payment_request.get('reference'),
            credit_line.uid
        )

        # returning disbursement data
        data_previus = StorePreviusDataQuerySet.find(
            {'key': key_to_find}
        )
        total_disbursements_previus = data_previus.get(
            'data', {}).get('disbursement', {})
        previus_disbursement = total_disbursements_previus.get(
            payment.get('disbursement_id'))

        query = {"uid": previus_disbursement.get('uid')}
        DisbursementQuerySet.update(query, previus_disbursement)

        # returning credit line data
        credit_line_previus = data_previus.get(
            'data', {}).get('credit_line', {})

        PaymentHandler.validate_reverse_credit_line(
            credit_line,
            credit_line_previus,
            payment
        )
        DisbursementHandler.clean_data_of_line_in_redis(str(credit_line.id))
        return {
            "status": PurchaseProcessStatusResponse.REVERSED_PAYMENT.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
            'created_at': get_now()
        }

    @staticmethod
    def validate_last_payment(payment_id: str) -> dict:
        """_summary_

        Args:
            payment_id (str): _description_

        Raises:
            PaymentsNotFound: Not found payment
            AmortizedPaymentAlreadyExists: Error deleted payment

        Returns:
            dict
        """
        payment = PaymentsQuerySet.find_first({
            "id": payment_id,
            "deleted_at": None
        })

        if not payment:
            raise PaymentsNotFound(payment_id)

        last_payment = PaymentsQuerySet.find_all(
            {'disbursement_id': payment.get('disbursement_id')})[-1]

        if payment.get('id') != last_payment.get('id'):
            raise AmortizedPaymentAlreadyExists

        return payment

    @staticmethod
    def reverse_payment_calculator(payment: dict):
        """_summary_

        Args:
            payment (dict): dict payment

        Raises:
            ErrorReversePayment: Error calculator
        """
        disbursement = DisbursementQuerySet.find({
            'id': payment.get('disbursement_id')
        })

        obj_calc = get_info_from_calculator(
            disbursement
        )

        response, code = obj_calc.payment_reverse({
            "app_uid": disbursement.uid,
            "reference": payment.get('id')
        })

        if code != 200:
            raise ErrorReversePayment(response)

    @staticmethod
    def validate_reverse_credit_line(credit_line: object,
                                     previus_credit_line: dict,
                                     payment: dict):
        """_summary_

        Args:
            credit_line (object): object credit_line
            previus_credit_line (dict): previous data of the line of credit
            payment (dict): payment to reverse
        """
        product = ProductsQuerySet.find({'uuid': credit_line.product_id})

        if product.allow_capital_reuse:
            capital_return = float(payment.get('capital'))
            DisbursementHandler.take_amount_from_enabled(
                credit_line, capital_return)
        else:
            query = {"uid": credit_line.uid}
            CreditLinesQuerySet.update(query, previus_credit_line)
