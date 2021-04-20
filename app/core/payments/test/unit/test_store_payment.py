from unittest import TestCase
from unittest.mock import patch
from app.core.payments.store_payment import StorePayment


def resolve_patch(patch: str):
    return f'app.core.payments.store_payment'


class TestAmortization(TestCase):

    #@patch(resolve_patch('store_payment.StorePayment'))
    def test_amortization(self):
        amortization = StorePayment()
        to_pay_for_line = {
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
        amount_paid = 200000

        result = amortization.amortization_calculate(
            to_pay_for_line,
            amount_paid
        )
        expected_result = {
            'remain': 0,
            'amount_by_app': {
                'app_id_1': 70000,
                'app_id_2': 130000
            }
        }
        self.assertDictEqual(result, expected_result)
