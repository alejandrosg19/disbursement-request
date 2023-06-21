
import json
import requests
import datetime
import uuid
from app.core.common.infraestructure.queryset import PaymentsQuerySet
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.utils import get_now
from app.core.common.utils import parse_date, meta_date
from app.core.common.enums import ResourcesCalculator
from config import settings
from .calculator_interface import CalculatorAbstract
from app.core.common.exceptions import (
    ProductConfigNotFound,
    ProductURLNotFound
)


class CalculateProcess(CalculatorAbstract):
    def __init__(self, **args):
        self.product = args.get('product')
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
        constants = self.disbursement["calculator_config"].get("constants", {})
        self.params = {
            "calculator": self.calculator_name.lower(),
            "credit_line": self.disbursement.uid,
            "params": {
                "capital": self.disbursement.original_principal,
                "init_date": self.specific_date,
                "payment_day": constants["payment_day"],
                "payday_limit": constants["payday_limit"],
                "base_year": constants["base_year"],
                "base_day": constants["base_day"],
                "business_days": constants["business_days"],
                "periods": self.disbursement.periods,
                "decimal_calibration": constants["decimal_calibration"],
                "format_values": constants["format_values"],
                "charges": {}  # TODO
            }
        }
        self.params["params"]["charges"].update(self.product.charges)

    def load_payments(self):
        pass

    def _end_of_day(self, date):
        return '{} 23:59:59'.format(date)

    def _calculate(self):
        modules_calculator = {
            ResourcesCalculator.DEBIT.value: self._get_debit,
            ResourcesCalculator.PAYMENT_PLAN.value: self._get_payment_plan,
        }
        modules_calculator[self.endpoint]()

    # TODO make wrapper error handler
    def _get_debit(self):
        url_format = self._build_url()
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
        url_format = self._build_url()
        response = requests.post(
            url_format,
            json=self.params,
            headers={
                'Content-Type': 'application/json'
            }
        )
        # TODO HANDLER ERRORS VALIDATORS
        self.result = response.json()

    def _build_url(self):
        endpoint = recursive_get(
            settings.SOURCES,
            f'CALCULATOR_{self.calculator_name}.{self.endpoint}',
            default=False
        )
        return "{}{}".format(self.source, endpoint)

    def _amortized_payments(self):
        query = {
            'disbursement_id': str(self.disbursement['id'])
        }
        payments_created_at = self._end_of_day(self.specific_date)
        payments = PaymentsQuerySet.find(payments_created_at, query)
        return payments

# Methods related with the response----------------------------------------
    def get_quotas(self, formatted=False):
        result = self.result
        payment_plan = result["payment_plan"]
        if not formatted:
            return payment_plan

        formatted_quotas = []
        for quota in payment_plan:
            number = int(quota["quota"])
            init_date = None
            if number == 1:
                init_date = meta_date(self.disbursement['plan_start_date'],
                                      date_format=True)
            else:
                quota_before_date = payment_plan[number - 1]['payment_date']
                init_date = str(parse_date(quota_before_date,
                                           no_time=True
                                           ) + datetime.timedelta(days=1))
            single_quota = {
                'uuid': str(uuid.uuid4()),
                'quota_number': number,
                'charges': quota.get("items", {}),
                'start_date': init_date,
                'payment_date': quota["payment_date"],
                'expire_date': quota["expire_date"],
                'difference_day': quota["difference_day"],
                'is_late': None,
                'late_till': None,
                'deleted_at': None
            }
            formatted_quotas.append(single_quota)

        return formatted_quotas

    def accumulated(self, formatted=False):
        content_accumulated = None

        with open(settings.MUCKS.get('payments'), 'r') as muck_payments:
            content = json.load(muck_payments)
            content_accumulated = content.get('accumulated')

        return content_accumulated

    def payment_cascade(self, formatted=True):
        # content_payment_cascade = None

        # with open(settings.MUCKS.get('payments'), 'r') as muck_payments:
        #     content = json.load(muck_payments)
        #     content_payment_cascade = content.get('payment_cascade')

        # return content_payment_cascade
        result = self.result
        # import pdb; pdb.set_trace()
        return result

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
        data = {
            'capital_paid_till_now': 0,
            'covered_quotas_capital': 0
        }
        current_payments = self._amortized_payments()
        if not current_payments:
            raise data

        saved_quotas = self.disbursement.quotas
        if not saved_quotas:
            raise data

        last_payment = current_payments[-1]
        last_payment_date = last_payment['date_at']

        total_capital_paid = sum(
            float(payment['capital']) for payment in current_payments)
        capital_till_last_payment = sum(float(quota['charges']['capital'])
                                        for quota in self.disbursement.quotas
                                        if quota['start_date'] <= last_payment_date)

        data['capital_paid_till_now'] = total_capital_paid
        data['covered_quotas_capital'] = capital_till_last_payment

        return data

    def disbursement_get_grace_period(self):
        pass

    def disbursement_get_exception_date(self):
        pass

    def get_info_meta_calculate(self):
        content_get_info_meta_calculate = None

        with open(settings.MUCKS.get('payments'), 'r') as muck_payments:
            content = json.load(muck_payments)
            content_get_info_meta_calculate = content.get('get_info_meta_calculate')

        return content_get_info_meta_calculate

    # TODO make wrapper error handler
    def send_payments(self, data):
        self.endpoint = 'payment'
        # url_format = self._build_url()
        # response = requests.post(
        #     url_format,
        #     json=data,
        #     headers={
        #         'Content-Type': 'application/json'
        #     }
        # )

        # TODO DELETE
        response_payment = None
        with open(settings.MUCKS.get('payments'), 'r') as muck_payments:
            content = json.load(muck_payments)
            response_payment = content.get('payment')

        self.result = response_payment
        return response_payment, 200

        # self.result = response.json()
        # return self.result, response.status_code
