
import requests
from config import settings, logger
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.utils import get_now
from app.core.common.enums import ResourcesCalculator
from .calculator_interface import CalculatorAbstract
from app.core.common.exceptions import (
    ProductConfigNotFound,
    ProductURLNotFound
)


class CalculateProcess(CalculatorAbstract):
    def __init__(self, **args):
        self.disbursement = args.get('disbursement')
        self.calculations_config = args.get('calculations_config')
        self.specific_date = args.get('specific_date', None)
        self.log_cal_sentry = args.get('log_cal_sentry', None)

        # Calculator info
        self.source = args.get('source', None)
        self.endpoint = args.get('endpoint', None)
        self.calculator_name = args.get('calculator_name', None)

        self.result = None

        if not self.specific_date:
            date_now = str(get_now(no_time=True))
            self.specific_date = date_now

    # Main method-------------------------------------------------------------
    def process(self):
        self._initialization()
        if not self.calculations_config:
            raise ProductConfigNotFound

        if not self.source:
            raise ProductURLNotFound

        calculations_step = self.calculations_config['calculation_steps']
        if calculations_step:
            for step in calculations_step:
                getattr(self, step)()
        self._calculate()

        return self

    # Methods related with the calculation itself------------------------------
    def _initialization(self):
        modules_calculator = {
            ResourcesCalculator.DEBIT.value: self._initialization_data_debit,
            ResourcesCalculator.PAYMENT_PLAN.value: self._initialization_data_debit_payment_plan
        }
        modules_calculator[self.endpoint]()

    def _initialization_data_debit(self):
        self.params = {
            'date': self.specific_date
        }

    def _initialization_data_debit_payment_plan(self):
        self.params = {
            'date': self.specific_date
        }

    def load_payments(self):
        pass

    def _end_of_day(self):
        pass

    def _calculate(self):
        modules_calculator = {
            ResourcesCalculator.DEBIT.value: self._get_debit,
            ResourcesCalculator.PAYMENT_PLAN.value: self._get_payment_plan,
        }
        modules_calculator[self.endpoint]()

    # TODO make wrapper error handler
    def _get_debit(self):
        endpoint = recursive_get(
            settings.SOURCES,
            f'CALCULATOR_{self.calculator_name}.{self.endpoint}',
            default=False
        )
        url_format = "{}{}".format(self.source, endpoint)
        url = url_format.replace('uid_application', self.disbursement.uid)
        response = requests.get(
            url,
            params=self.params,
            headers={
                'Content-Type': 'application/json'
            }
        )
        self.result = response.json()

    # TODO make wrapper error handler
    def _get_payment_plan(self):

        import pdb
        pdb.set_trace()
        pass

    def _amortized_payments(self):
        pass

# Methods related with the response----------------------------------------
    def get_quotas(self):
        pass

    def accumulated(self):
        pass

    def payment_cascade(self):
        pass

    def _format_details(self):
        pass
    # Methods related with the raw response------------------------------------

    def payments(self):
        pass

    def payment_plan(self):
        pass

    def to_pay_at_date(self):
        pass

    def quotas_capital_and_payments_capital(self):
        pass

    def disbursement_get_grace_period(self):
        pass

    def disbursement_get_exception_date(self):
        pass

    def get_info_meta_calculate(self):
        pass
