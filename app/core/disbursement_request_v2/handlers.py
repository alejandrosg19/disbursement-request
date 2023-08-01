import random
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.helpers import get_base_records
from app.core.disbursement_request_v2.exceptions import InputMissing
from app.core.common.calculate_process_v2 import CalculateProcess


class DisbursementHandler:
    @staticmethod
    def payment_plan(params: dict) -> dict:
        """_summary_

        Args:
            params (dict): _description_

        Returns:
            dict: {
                    "principalAmount":1000000,
                    "numberOfPeriods":12,
                    "startDate":"2023-03-15",
                    "productId":"a54da18a"
                }
        """
        valid_inputs = ["principalAmount", "numberOfPeriods", "startDate"]
        device_iva = params.get("deviceIva", None)
        inputs_not_found = []
        for input in valid_inputs:
            if input not in params:
                inputs_not_found.append(input)

        if inputs_not_found:
            raise InputMissing(inputs_not_found)

        _, product, _ = get_base_records({'productId': params['productId']})
        calculator_constants = recursive_get(product.calculator_config,
                                             'calculator_values.constants',
                                             default={}
                                             )

        calculator_constants["capital"] = int(params.get("principalAmount"))
        calculator_constants["init_date"] = params.get("startDate")
        calculator_constants["periods"] = int(params.get("numberOfPeriods"))

        company_name = product.company.get("name", "")

        company_name = product.company.get("name", "")
        credit_line = random.randint(1000000, 2000000)
        data_to_send = {
            "calculator": company_name.lower(),
            "credit_line": credit_line,
            "params": calculator_constants
        }
        data_to_send["params"]["charges"] = product.charges
        if device_iva in ["true", True, 1]:
            data_to_send["params"]["other_capitals"] = product.other_capitals

        return CalculateProcess.payment_plan(data_to_send)
