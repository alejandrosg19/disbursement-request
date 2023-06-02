
from .calculator_interface import CalculatorAbstract


class CalculateProcess(CalculatorAbstract):
    def __init__(self, **args):
        pass

    # Main method-------------------------------------------------------------
    def process(self):
        self._initialization()
        if not self.calculations_config:
            raise "ProductConfigNotFound"

        calculations_step = self.calculations_config['calculation_steps']
        if calculations_step:
            for step in calculations_step:
                getattr(self, step)()
        self._calculate()

        return self

    # Methods related with the calculation itself------------------------------
    def _initialization(self):
        pass

    def load_payments(self):
        pass

    def _end_of_day(self):
        pass

    def _calculate(self):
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
