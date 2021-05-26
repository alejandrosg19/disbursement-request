from unittest import TestCase
from unittest.mock import patch
from app.core.payments.store_payment import StorePayment


class TestAmortization(TestCase):
    def setUp(self):
        super(TestAmortization, self).setUp()

        self.to_pay_for_line = [
            {
                "value": 70000,
                "total": 150000,
                "date": "2020-08-18",
                "last_quota": 30000,
                "uid": "1"
            },
            {
                "value": 250000,
                "total": 200000,
                "date": "2020-08-18",
                "last_quota": 100000,
                "uid": "2"
            }
        ]
        self.amount_paid = 200000

        self.expected_result = {
            'remain': 0,
            'amount_by_app': {
                '1': 70000,
                '2': 130000
            }
        }

    def test_amortization(self):
        use_case_amortization = StorePayment()

        result = use_case_amortization.amortization_calculate(
            self.to_pay_for_line,
            self.amount_paid
        )
        self.assertDictEqual(result, self.expected_result)
