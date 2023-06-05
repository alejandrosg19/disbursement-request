
import requests
from config import settings, logger
from app.core.common.utils import get_now
from .calculator_interface import CalculatorAbstract
from app.core.common.exceptions import CalculatorError
from constants_and_utils.utils.helpers import recursive_get


class CalculateProcess(CalculatorAbstract):
    def __init__(self, **args):
        self.disbursement = args.get('disbursement')
        self.calculations_config = args.get('calculations_config')
        self.specific_date = args.get('specific_date', None)
        self.log_cal_sentry = args.get('log_cal_sentry', None)
        self.result = None

        if not self.specific_date:
            date_now = str(get_now(no_time=True))
            self.specific_date = date_now

    # Main method-------------------------------------------------------------
    def process(self):
        self._initialization()
        if not self.calculations_config:
            raise "ProductConfigNotFound"

        # calculations_step = self.calculations_config['calculation_steps']
        # if calculations_step:
        #     for step in calculations_step:
        #         getattr(self, step)()
        self._calculate()

        return self

    # Methods related with the calculation itself------------------------------
    def _initialization(self):
        import pdb; pdb.set_trace()
        self.params = {
            'date': self.specific_date
        }

    def load_payments(self):
        pass

    def _end_of_day(self):
        pass

    def _calculate(self):
        url = recursive_get(settings.SOURCES,
                            'CALCULATOR_MOVISTAR.debt',
                            default=False
                            )

        url = url.replace('uid_application', self.disbursement.uid)

        # self.use_payment_plan_url = False if self.use_payment_plan_url in [
        #     '0', 0, False, 'False'] else True

        # if self.use_payment_plan_url:
        #     logger.info("Usando URL del payment Plan")
        #     url = recursive_get(settings.SOURCES,
        #                         'CALCULATOR.payment_plan',
        #                         default=False
        #                         )
        headers = {
            'Content-Type': 'application/json'
        }
        try:
            if self.log_cal_sentry:
                data_error = "Data to calculator {} disbursement:uuid {}".format(
                    str(self.params),
                    self.disbursement['uuid']
                )
                logger.info(data_error)
            response = requests.get(
                url,
                params=self.params,
                headers=headers
            )
            if response.status_code == 500 or response.status_code == 400:
                error = "error: {} data send {}".format(
                    str(response.text),
                    str(self.params)
                )
                logger.error(error)

                if self.raise_error:
                    raise CalculatorError
                self.error_ms_calculator = error
                return {}

            self.result = response.json()
            response.raise_for_status()

        except requests.exceptions.RequestException as e:
            error = 'calculator error: {}, confi: {}'.format(
                e,
                str(self.params)
            )
            logger.error(error)

            if self.raise_error:
                raise RuntimeError(error)
            self.error_ms_calculator = error
            return {}

        except ValueError as e:
            error = 'Calculator error {} data send: {}'.format(
                e, self.params
            )
            logger.error(error)

            if self.raise_error:
                raise CalculatorError
            self.error_ms_calculator = error
            return {}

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
