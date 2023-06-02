from app.core.common.helpers import get_data_for_line
from app.core.common.utils import validate_full_date
from app.core.payments_v2.exceptions import InvalidFormatDate
from app.core.payments.payment_handler import PaymentHandler as PaymentRun
from app.core.payments_v2.store_payment import StorePayment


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

        credit_line, disbursements = get_data_for_line(
            data.get("credit_reference", None)
        )

        disbursement_id = data.get('disbursement_id', None)
        data['is_debit'] = data.get('is_debit', "false")
        if disbursement_id:
            data["credit_reference"] = disbursement_id

        # Get payment request
        data["save_payment"] = False
        _, payment_request = PaymentRun.run(data)

        # Get total debt
        store_payment = StorePayment()
        store_payment.run(payment_request)
        values_to_pay = store_payment.get_values_to_pay(disbursements)
        print(values_to_pay)

        # import pdb; pdb.set_trace()
