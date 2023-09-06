from app.core.common.helpers import get_base_records, get_data_for_line
from app.core.common.utils import (
    get_now,
    dict_to_redis_format,
    validate_full_date
)
from app.core.payments_v2.store_payment import StorePayment
from app.core.payments_v2.exceptions import InvalidFormatDate
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    PaymentRequestSqlQuerySet,
    StorePreviusDataQuerySet
)
from app.core.payments.payment_handler import PaymentHandler as PaymentRun
from app.core.common.enums import (
    PurchaseProcessStatusCodeResponse,
    PurchaseProcessStatusResponse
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

        contact, _, _ = get_base_records(
            {'contactId': payment_request["contact_id"]})

        credit_line = CreditLinesQuerySet.find({
            'id': payment_request["credit_line_id"],
            'is_active': True
        })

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

        data_credit_to_redis = dict_to_redis_format(
            credit_line.to_json())

        key = REVERSE_PAYMENT_REFERENCE.format(
            reference,
            credit_line.uid)

        list_disbursements = {}

        for disbursement in disbursements:
            data_disbursment_to_redis = dict_to_redis_format(
                disbursement.to_json())

            list_disbursements[disbursement['uid']] = data_disbursment_to_redis

        save_data = {
            'key': key,
            'created': get_now(),
            'data':  {
                'credit_line': data_credit_to_redis,
                'disbursement': list_disbursements
            }
        }

        StorePreviusDataQuerySet.save_record(save_data)

    @staticmethod
    def payment_reverse(payment_request_reference):
        query_payment_request = {
            "reference": payment_request_reference,
            "deleted_at": None
        }
        payment_request = PaymentRequestSqlQuerySet.find(
            query_payment_request
        )
        credit_line = CreditLinesQuerySet.find({'id': payment_request.get('credit_line_id')})

        key_to_find = REVERSE_PAYMENT_REFERENCE.format(
            payment_request_reference,
            credit_line.uid
        )

        print(key_to_find)
