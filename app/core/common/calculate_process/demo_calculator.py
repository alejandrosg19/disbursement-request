
import uuid
import datetime
import requests
from config import logger
from .calculator_interface import CalculatorAbstract
from app.core.common.enums import ResourcesCalculator
from app.core.common.utils import parse_date, meta_date
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.infraestructure.queryset import PaymentsQuerySet
from app.core.common.utils import add_or_substract_time, get_now, long_date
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
        self._endpoints_paths_configuration()

        if not self.specific_date:
            date_now = str(get_now(no_time=True))
            self.specific_date = date_now

    def _endpoints_paths_configuration(self):
        self._endpoints_paths = {
            'debt': '/api/v1/application/{}/debt'.format(
                    'uid_application'
            ),
            'payment_plan_test': (
                'https://calculator.sg-movistarmoneyempresas.co/api/v1/payment-plan-simulation'),
            "payment_plan": '/api/v1/payment-plan-simulation',
            "payment": '/api/v1/application/payment'
        }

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
            self._endpoints_paths,
            self.endpoint,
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
            items = quota.get("items", {})
            single_quota = {
                'uuid': str(uuid.uuid4()),
                'quota_number': number,
                'raw_object': quota,
                'charges': {},
                'start_date': init_date,
                'payment_date': quota["payment_date"],
                'expire_date': quota["expire_date"],
                'difference_day': quota["difference_day"],
                'is_late': None,
                'late_till': None,
                'deleted_at': None
            }
            # TODO quota_value is going to chage by total_quota_value
            quota_value = quota.get("quota_value", None)
            total_quota_value = quota.get("total_quota_value", None)
            single_quota["charges"]["cuota"] = quota_value

            if total_quota_value:
                single_quota["charges"]["cuota"] = total_quota_value

            capital = items["capital"]
            single_quota["charges"]["capital"] = capital["value"]

            # load charges simulator
            capital_charges = items["capital"]["charges"]
            for name_charge, value_charge in capital_charges.items():
                single_quota["charges"][name_charge] = value_charge["total"]
                formatted_quotas.append(single_quota)

        return formatted_quotas

    def accumulated(self, formatted=False):
        result = self.result
        if not result['data']:
            return {}

        if 'charges_resume' in result['data']:
            charges_resume = [result['data']['charges_resume']]
        else:
            charges_resume = result['data']

        if not formatted:
            return charges_resume

        # TODO add chargues capital
        sum_values = self._sum_values_quotas(charges_resume, ['date'])
        charges = sum_values['charges']
        result = self._format_details(charges, 'total')
        result['capital_paid'] = sum_values['amortized_capital']

        return result

    def payment_cascade(self, formatted=True):
        result = self.result

        if 'charges_resume' in result['data']:
            # when consulting debt
            charges_resume = [result['data']['charges_resume']]
        else:
            # when a payment is amortized
            charges_resume = result['data']

        if not formatted:
            return charges_resume

        # TODO add chargues capital
        sum_values = self._sum_values_quotas(charges_resume, ['date'])
        charges = sum_values['charges']

        if 'charges_resume' in result['data']:
            # when consulting debt
            result = self._format_details(charges, 'value')
        else:
            # when a payment is amortized
            result = self._format_details(charges, 'amortized')

        result['capital_paid'] = sum_values['amortized_capital']

        return result

    # Add the values ​​of the two dictionaries of 'capital' and 'capital_iva' from the calculator's answer
    def _sum_values_quotas(self, quotas, skip_values):
        charges = {}
        for quota in quotas:
            for _, value in quota['items'].items():
                charges = self._sum_values_charges(value, charges, skip_values)

        return charges

    def _sum_values_charges(self, data_calculator, charges, skip_values):
        new_charges = charges
        data = data_calculator

        for key, value in data.items():
            if isinstance(value, dict):
                new_charges[key] = new_charges[key] if key in new_charges else {}
                continue

            if key not in new_charges:
                new_charges[key] = value
            else:
                new_charges[key] += value

        for key, value in data['charges'].items():
            if key not in new_charges['charges']:
                new_charges['charges'][key] = {}

            for sub_key, sub_value in data['charges'][key].items():
                if (sub_key not in new_charges['charges'][key]) or (sub_key in skip_values):
                    new_charges['charges'][key][sub_key] = sub_value
                else:
                    new_charges['charges'][key][sub_key] += sub_value

        return new_charges

    def _format_details(self, charges, accumulated_or_cascade):
        charges_detail = []
        readable_charges = {}
        charges_total = 0
        taxes_total = 0
        for charge_name, values in charges.items():
            if accumulated_or_cascade not in values:
                values[accumulated_or_cascade] = 0

            readable_charges[charge_name] = {}
            charge_resume = {
                'code': charge_name,
                'name': charge_name,
                'quantity': 1,
                'unity_price': values[accumulated_or_cascade],
                'base': values[accumulated_or_cascade],
                'discount': 0,
                'neto': values[accumulated_or_cascade],
                'total_taxes': 0,
                'total': values[accumulated_or_cascade],
                'taxes': []
            }
            readable_charges[charge_name]['value'] = charge_resume['total']
            readable_charges[charge_name]['taxes'] = charge_resume['total_taxes']
            readable_charges[charge_name]['total'] = charge_resume['total']
            taxes_total += charge_resume['total_taxes']
            charges_total += charge_resume['total']
            charges_detail.append(charge_resume)

        final_object = {
            'charges_total': charges_total,
            'charges_detail': charges_detail,
            'taxes_total': taxes_total,
            'readable_charges': readable_charges
        }

        return final_object
    # Methods related with the raw response------------------------------------

    def payments(self):
        # get amortized payments from calculator
        return []

    def payment_plan(self):
        return {}

    def to_pay_at_date(self):
        response = {
            'value': 0,
            'total': 0,
            'date': "-",
            'last_quota': 0
        }
        resume = self.result["data"]
        if resume:
            resume = resume.get("charges_resume", {})
            response['value'] = resume.get("total_credit", 0)
            response['total'] = resume.get("max_allowed_payment", 0)
            response["date"] = resume.get("payment_date", "")
            response['last_quota'] = resume.get("total_late_quota", 0)
        return response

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

    # It is done after making a payment
    def get_info_meta_calculate(self):
        result = self.result

        if 'charges_resume' in result['data']:
            return {}

        self.consult_debt()

        return {
            # "paymentPlan": ?? ,
            "paymentsDone": self.payments(),
            "todayToPay": self.to_pay_at_date()
        }

    def send_payments(self, data):
        self.endpoint = 'payment'
        url_format = self._build_url()
        response = requests.post(
            url_format,
            json=data,
            headers={
                'Content-Type': 'application/json'
            }
        )
        self.result = response.json()
        if response.status_code == 500 or response.status_code == 400 or not self.result['data']:
            error = "Error send payment: {} url: {} data send {}".format(
                str(response.text),
                str(url_format),
                str(data)
            )
            logger.error(error)
            return response.text, 500

        return self.result, response.status_code

    # It is done after making a payment
    def consult_debt(self):
        expire_date_quota_paid = self.result['data'][-1]['expire_date']

        # TODO 10 days are added for the new calculator query due to their bug, but only 1 day should be added
        new_specific_date = add_or_substract_time(
            parse_date(long_date(expire_date_quota_paid)),
            {"days": 10},
            "sum"
        )
        self.specific_date = meta_date(new_specific_date, True)
        self.endpoint = ResourcesCalculator.DEBIT.value
        self.process()
