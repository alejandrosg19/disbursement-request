from app.core.common.utils import validate_full_date
from app.core.payments_v2.store_payment import StorePayment
from app.core.payments_v2.exceptions import InvalidFormatDate
from app.core.payments.payment_handler import PaymentHandler as PaymentRun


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

        # import pdb; pdb.set_trace()
