from abc import ABC, abstractmethod


class CalculatorAbstract(ABC):
    def process(self):
        """
        Init process
        """
        pass

    def _initialization(self):
        """
        _initialization
        """
        pass

    def load_payments(self):
        '''
        Add payment
        '''
        pass

    def _end_of_day(self):
        """
        Get en day
        """
        pass

    def _calculate(self):
        """
        process calcualte
        """
        pass

    def _amortized_payments(self):
        """Amortize payment
        """
        pass

    def get_quotas(self):
        """
        Get quotas
        """
        pass

    def accumulated(self):
        """
        Get accumulated
        """
        pass

    def payment_cascade(self):
        """
        Add payment cascade
        """
        pass

    def _format_details(self):
        """
        format details
        """
        pass

    def payments(self):
        """
        Get payments
        """
        pass

    def payment_plan(self):
        """
        Pay plan
        """
        pass

    def to_pay_at_date(self):
        """
        Get to pay date
        """
        pass

    def quotas_capital_and_payments_capital(self):
        """
        Get quotas capital
        """
        pass

    def disbursement_get_grace_period(self):
        '''
        Add grace period
        '''
        pass

    def disbursement_get_exception_date(self):
        """
        add exception date
        """
        pass

    def get_info_meta_calculate(self):
        """
        Get meta calculate
        """
        pass
