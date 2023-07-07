from app.core.common.helpers import get_base_records
from app.core.common.utils import validate_full_date
# from app.core.payments_v2.store_payment import StorePayment
from app.core.payments_v2.store_payment2 import StorePayment
from app.core.payments_v2.exceptions import InvalidFormatDate
from app.core.common.infraestructure.queryset import CreditLinesQuerySet
from app.core.payments.payment_handler import PaymentHandler as PaymentRun
from app.core.common.enums import (
    PurchaseProcessStatusCodeResponse,
    PurchaseProcessStatusResponse
)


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

        if disbursement_id:
            data["credit_reference"] = disbursement_id

        # Get payment request
        data["payment_processed"] = True
        _, payment_request = PaymentRun.run(data)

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
