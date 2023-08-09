
from app.core.common.calculate_process.calculator_v2 import CalculateProcess


class CalculateProcess(CalculateProcess):
    def __init__(self, **args):
        super.__init__(args)

    def _endpoints_paths_configuration(self):
        self._endpoints_paths = {
            'debt': '/api/v1/application/{}/debt'.format(
                    'uid_application'
            ),
            'payment_plan_test_mvistar': (
                'https://calculator.sg-movistar.co/api/v1/payment-plan-simulation'),
            "payment_plan": '/api/v1/payment-plan-simulation',
            "payment": '/api/v1/application/payment'
        }
