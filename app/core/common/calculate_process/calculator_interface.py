from abc import ABC, abstractmethod


class CalculatorAbstract(ABC):
    @abstractmethod
    def process(self):
        pass

    @abstractmethod
    def _initialization(self):
        pass

    def load_payments(self):
        '''
        Add payment
        '''
        pass

    @abstractmethod
    def _end_of_day(self):
        pass

    @abstractmethod
    def _calculate(self):
        pass

    @abstractmethod
    def _amortized_payments(self):
        pass

    @abstractmethod
    def get_quotas(self):
        pass

    @abstractmethod
    def accumulated(self):
        pass

    @abstractmethod
    def payment_cascade(self):
        pass

    @abstractmethod
    def _format_details(self):
        pass

    @abstractmethod
    def payments(self):
        pass

    @abstractmethod
    def payment_plan(self):
        pass

    @abstractmethod
    def to_pay_at_date(self):
        pass

    @abstractmethod
    def quotas_capital_and_payments_capital(self):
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

    @abstractmethod
    def get_info_meta_calculate(self):
        pass
