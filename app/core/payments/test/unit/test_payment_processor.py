from unittest import TestCase
from unittest.mock import patch
from app.core.payments.payment_processor import StorePayment


class TestAmortization(TestCase):
    def setUp(self):
        super(TestAmortization, self).setUp()

        self.to_pay_for_line = {
            "app_id_1": {
                "value": 70000,
                "total": 150000,
                "date": "2020-08-18",
                "last_quota": 30000
            },
            "app_id_2": {
                "value": 250000,
                "total": 200000,
                "date": "2020-08-18",
                "last_quota": 100000
            }
        }
        self.amount_paid = 200000

        self.expected_result = {
            'remain': 0,
            'amount_by_app': {
                'app_id_1': 70000,
                'app_id_2': 130000
            }
        }

    def test_amortization(self):
        use_case_amortization = StorePayment()

        result = use_case_amortization.amortization_calculate(
            self.to_pay_for_line,
            self.amount_paid
        )
        self.assertDictEqual(result, self.expected_result)
