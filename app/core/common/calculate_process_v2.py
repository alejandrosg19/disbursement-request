import requests
from constants_and_utils.utils.helpers import recursive_get
from config import settings
from app.core.common.utils import get_now
from app.core.common.handler_errors.payment_plan import handle_exceptions_payment_plan


class CalculateProcess:
    def __init__(self, **args):
        self.contact = args.get('contact', None)
        self.app = args.get('app', None)
        self.specific_date = args.get(
            'specific_date', str(get_now(no_time=True)))

    # Main method-------------------------------------------------------------
    def process(self):
        """
        Init process
        """
        pass

    @staticmethod
    @handle_exceptions_payment_plan
    def payment_plan(body: dict) -> dict:
        """_summary_
        Args:
            body (dict): {
                    "calculator":"movistar",
                    "credit_line":1093520,
                    "params":{
                        "capital":500000,
                        "payment_day":19,
                        "payday_limit":4,
                        "base_year":360,
                        "base_day":30,
                        "periods":12,
                        "effective_annual_rate":0.4,
                        "due_effective_annual_rate":0.28,
                        "iva":19,
                        "decimal_calibration":2,
                        "format_values":false,
                        "init_date":"2023-03-15"
                    },
                    "other_capitals":{ # Optional
                        "capital_iva":{
                            "value":0,
                            "percentage":19,
                            "charges":{
                                "interest_iva":19
                            }
                        }
                    }
                }
        """
        url = recursive_get(settings.SOURCES,
                            'CALCULATOR_MOVISTAR.payment_plan_test',
                            default=False
                            )
        response = requests.post(
            url,
            json=body,
            headers={
                'Content-Type': "application/json"
            }
        )
        return response.json()
