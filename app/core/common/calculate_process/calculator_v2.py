
import datetime
import requests
from config import logger
from app.core.common.enums import ResourcesCalculator
from app.core.common.exceptions import CalculatorError
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.utils import add_or_substract_time, long_date
from app.core.common.calculate_process.default_calculator import CalculateProcess
from app.core.common.enums import VersionsCalculator
from app.core.common.handler_errors.payment_plan import handle_exceptions_payment_plan
from app.core.common.utils import (
    merge_dicts,
    parse_date,
    meta_date,
    get_now
)
from app.core.common.helpers import (
    format_quotas_calculator,
    get_active_nearest_future_quote
)
from app.core.common.exceptions import (
    NotCurrentPayment,
    NotQuotaSaved
)
CONTENT_TYPE = {
    'Content-Type': 'application/json'
}


class CalculateProcess(CalculateProcess):
    def __init__(self, **args):
        super().__init__(**args)
        self._endpoints_paths_configuration()

    def _endpoints_paths_configuration(self):
        self._endpoints_paths = {
            "debt": '/api/v1/application/{}/debt'.format(
                    'uid_application'
            ),
            "payment_plan": '/api/v1/payment-plan-simulation',
            "payment": '/api/v1/application/payment',
            "payment_reverse": '/api/v1/reverse_payments'
        }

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
        if self.cut_day_consultation:
            future_quota = get_active_nearest_future_quote(
                self.disbursement.quotas
            )
            date_to_send = future_quota.get("cut_day")
            if not date_to_send:
                date_to_send = future_quota.get("payment_date")

            last_date_app = str(
                self.disbursement.plan_finish_date).split(" ")[0]
            if get_now(True) > last_date_app:
                date_to_send = get_now(True)
            self.params["date"] = date_to_send

    def _initialization_data_debit_payment_plan(self):
        constants = self.disbursement["calculator_config"].get(
            "constants", {})
        self.params = {
            "calculator": self.calculator_name.lower(),
            "credit_line": self.disbursement.uid,
            "params": constants,
            "charges": self.disbursement.calculator_config.get("charges")
        }
        self.params["params"]["capital"] = float(self.disbursement.principal)
        self.params["params"]["init_date"] = self.specific_date
        self.params["params"]["periods"] = self.disbursement.periods
        if not constants.get("additional_config", None):
            self.params["params"]["additional_config"] = getattr(
                self.product,
                "additional_config", {})
        if self.iva_device:
            self.params["params"]["other_capitals"] = self.product.other_capitals

        if self.calculator_name.lower() == VersionsCalculator.CREDITOO.value:
            self.params["params"]["payment_day"] = self.specific_date.split(
                "-")[-1]

    def _end_of_day(self):
        return '{} 23:59:59'.format(self.specific_date)

    def _calculate(self):
        modules_calculator = {
            ResourcesCalculator.DEBIT.value: self._get_debit,
            ResourcesCalculator.PAYMENT_PLAN.value: self._get_payment_plan,
        }
        modules_calculator[self.endpoint]()

    @handle_exceptions_payment_plan
    def _get_debit(self):
        url_format = self._build_url()
        url = url_format.replace('uid_application', self.disbursement.uid)
        self.response = requests.get(
            url,
            params=self.params,
            headers=CONTENT_TYPE
        )
        self.result = self.response.json()
        if self.log_cal_sentry:
            logger.info(
                f"Consulta {self.response.url}, respuesta {self.result}")
        if self.response.status_code != 200:
            data = {
                "error": self.response.text,
                "url": self.response.url,
                "data_sent": self.params
            }
            logger.error(f"Error in calculator in get_debit: {data}")
            raise CalculatorError(f"in get_debit error: {data}")

    @handle_exceptions_payment_plan
    def _get_payment_plan(self):
        url_format = self._build_url()
        self.response = requests.post(
            url_format,
            json=self.params,
            headers=CONTENT_TYPE
        )
        self.result = self.response.json()

        if self.response.status_code != 200:
            data = {
                "error": self.response.text,
                "url": self.response.url,
                "data_sent": self.params
            }
            logger.error(f"Error in calculator in payment_plan: {data}")
            raise CalculatorError(f"in payment_plan error: {data}")

    def _build_url(self):
        endpoint = recursive_get(
            self._endpoints_paths,
            self.endpoint,
            default=False
        )
        return "{}{}".format(self.source, endpoint)

# Methods related with the response----------------------------------------
    def get_quotas(self, formatted=False):
        payment_plan = self.result["payment_plan"]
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
            single_quota = format_quotas_calculator(
                quota, number, init_date
            )
            formatted_quotas.append(single_quota)
        return formatted_quotas

    def accumulated(self, formatted=False):
        response = self.result
        if not response['data']:
            return {}

        if 'charges_resume' in response['data']:
            # when consulting debt
            charges_resume = response['data']['charges_resume']
        else:
            # when a payment is amortized
            charges_resume = response['data']['debt']['charges_resume']

        if not formatted:
            return charges_resume

        charges = charges_resume['items']['capital']['charges']
        charges['mora'] = charges.pop("capital_late_interest")
        charges.pop("capital_late")
        result = self._format_details(charges, 'total')

        result['last_quota_capital'] = charges_resume['total_late_quota']
        result['quota_capital'] = charges_resume['items']['capital']['value']
        result['value'] = charges_resume['total_quota']
        result['total_capital'] = charges_resume['total_credit']
        return result

    def payment_cascade(self, formatted=True):
        result = self.result
        capital_paid = 0

        if 'charges_resume' in result['data']:
            # when consulting debt
            charges_resume = result['data']['charges_resume']
        else:
            # when a payment is amortized
            amortization_resume = result['data'].get('amortization_resume', {})
            charges_base = amortization_resume['quotas']['capital']
            charges_to_mergue = {}

            if amortization_resume.get('other_process'):
                charges_to_mergue = amortization_resume['other_process']

            charges_resume = merge_dicts(charges_base, charges_to_mergue)

        if not formatted:
            return charges_resume

        if 'charges_resume' in result['data']:
            # when consulting debt
            charges = charges_resume['items']['capital']['charges']
            charges['mora'] = charges.pop('capital_late_interest')
            charges.pop('capital_late')
            result = self._format_details(charges, 'value')
        else:
            # when a payment is amortized
            capital_paid = charges_resume.pop('amortized_capital')

            result = self._format_details_payment_amortized(charges_resume)
            result['capital_paid'] = capital_paid

        return result

    def _format_details(self, charges: dict = {}, accumulated_or_cascade: str = ""):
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
                'value': values['value'],
                'base': values['value'],
                'total': (values['value'] + values['tax_value']),
                'taxes': [
                    {
                        'code': "iva",
                        'name': "iva",
                        'base': values['value'],
                        'val': values['tax_value'],
                    }
                ]
            }

            readable_charges[charge_name]['value'] = charge_resume['value']
            readable_charges[charge_name]['taxes'] = charge_resume['taxes'][0]['val']
            readable_charges[charge_name]['total'] = charge_resume['total']

            if 'amortized_value' in values:
                readable_charges[charge_name]['value'] = (
                    values['value'] - values['amortized_value']
                )
                readable_charges[charge_name]['taxes'] = (
                    values['tax_value'] - values['amortized_tax_value']
                )
                readable_charges[charge_name]['total'] = (
                    values['total'] - values['amortized_value'] -
                    values['amortized_tax_value']
                )

            taxes_total += charge_resume['taxes'][0]['val']
            charges_total += charge_resume['total']
            charges_detail.append(charge_resume)

        final_object = {
            'charges_total': charges_total,
            'charges_detail': charges_detail,
            'taxes_total': taxes_total,
            'readable_charges': readable_charges
        }

        return final_object

    def _format_details_payment_amortized(self, charges: dict = {}):
        charges_detail = []
        readable_charges = {}
        charges_total = 0
        taxes_total = 0
        for charge_name, values in charges.items():
            readable_charges[charge_name] = {}
            charge_resume = {
                'code': charge_name,
                'name': charge_name,
                'value': values['amortized_value'],
                'base': values['amortized_value'],
                'total': (values['amortized_value'] + values['amortized_tax_value']),
                'taxes': [
                    {
                        'code': "iva",
                        'name': "iva",
                        'base': values['amortized_value'],
                        'val': values['amortized_tax_value'],
                    }
                ]
            }
            readable_charges[charge_name]['value'] = charge_resume['value']
            readable_charges[charge_name]['taxes'] = charge_resume['taxes'][0]['val']
            readable_charges[charge_name]['total'] = charge_resume['total']
            taxes_total += charge_resume['taxes'][0]['val']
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

    def payment_plan(self):
        quotas = {}
        if self.disbursement and self.disbursement.quotas:
            for quota in self.disbursement.quotas:
                quotas[str(quota["quota_number"])] = quota["raw_object"]
            return quotas
        return []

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
            response['value'] = resume.get("total_quota", 0)
            response['total'] = resume.get("total_credit", 0)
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
            raise NotCurrentPayment

        saved_quotas = self.disbursement.quotas
        if not saved_quotas:
            raise NotQuotaSaved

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

    # It is done after making a payment
    def get_info_meta_calculate(self):
        result = self.result

        if 'charges_resume' in result['data']:
            return {}

        self.consult_debt()
        return {
            "paymentsDone": self.payments(),
            "todayToPay": self.to_pay_at_date()
        }

    def send_payments(self, data):
        self.endpoint = 'payment'
        url_format = self._build_url()
        response = requests.post(
            url_format,
            json=data,
            headers=CONTENT_TYPE
        )
        logger.info(f"Envio de pago a url {url_format}: {data}")
        self.result = response.json()
        if response.status_code in [500, 400] or not self.result['data']:
            error = "Error send payment: {} url: {} data send {}".format(
                str(response.text),
                str(url_format),
                str(data)
            )
            logger.error(f"Error in calculator in send_payments: {error}")
            return response.text, 500

        return self.result, response.status_code

    # It is done after making a payment
    def consult_debt(self):
        expire_date_quota_paid = self.result['data'][-1]['expire_date']

        new_specific_date = add_or_substract_time(
            parse_date(long_date(expire_date_quota_paid)),
            {"days": 10},
            "sum"
        )
        self.specific_date = meta_date(new_specific_date, True)
        self.endpoint = ResourcesCalculator.DEBIT.value
        self.process()

    def payment_reverse(self, data):
        self.endpoint = 'payment_reverse'
        url_format = self._build_url()
        response = requests.post(
            url_format,
            json=data,
            headers=CONTENT_TYPE
        )
        self.result = response.json()
        if response.status_code in [500, 400] or not self.result.get("data", None):
            error = "Error send payment: {} url: {} data send {}".format(
                str(response.text),
                str(url_format),
                str(data)
            )
            logger.error(f"Error in calculator in payment_reverse: {error}")
            return response.text, 500

        return self.result, response.status_code
