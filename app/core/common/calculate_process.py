import requests
import datetime
import uuid
import ast
from config import logger
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.utils import dictionary_nearest_date, get_now
from config import settings
from app.core.common.utils import parse_date, meta_date
from app.core.common.enums import DisbursementStatus
from app.core.common.infraestructure.queryset import (
    PaymentsQuerySet,
    DisbursementQuerySet,
    PrepaidQuerySet
)
from app.core.common.exceptions import (
    ScopeNotFound,
    CalculatorError,
    ProductConfigNotFound,
    CalculatorObjectNotFound,
    PaymentConfNotFound
)


class CalculateProcess:
    def __init__(self, **args):
        self.contact = args.get('contact')
        self.product = args.get('product')
        self.disbursement = args.get('disbursement')
        self.calculations_config = args.get('calculations_config')
        self.specific_date = args.get('specific_date', None)
        self.log_cal_sentry = args.get('log_cal_sentry', None)
        self.raise_error = args.get('raise_error', True)
        self.calculator_object = None
        self.result = None
        self.quotas = None
        self.charges_detail = None
        self.accumulated_charges = None
        self.error_ms_calculator = ""
        self.use_payment_plan_url = args.get('use_payment_plan_url', False)
        if not self.specific_date:
            date_now = str(get_now(no_time=True))
            self.specific_date = date_now

    # Main method-------------------------------------------------------------

    def process(self):
        self._initialization()
        if not self.calculations_config:
            raise ProductConfigNotFound

        calculations_step = self.calculations_config['calculation_steps']
        if calculations_step:
            for step in calculations_step:
                getattr(self, step)()
        self._calculate()

        return self

    # Methods related with the calculation itself------------------------------
    def _initialization(self):
        calculator_versions = {
            1: self.get_calculator_v1,
            2: self.get_calculator_v2
        }

        self.object_version = int(settings.OBJECT_VERSION_TO_SEND)
        calculator_object = calculator_versions.get(self.object_version)

        if calculator_versions.get(self.object_version, None):
            calculator_object = calculator_versions.get(self.object_version)

        else:
            logger.error(" Calculator Object not defined")
            raise CalculatorObjectNotFound

        self.calculator_object = {
            'product': self.disbursement['calculator_config']['product'],
            'user': {
                'id': self.contact['uuid'],
                'name': self.contact['name'],
            },
        }
        calculator_object()

        if self.specific_date:
            self.calculator_object['specificDate'] = self.specific_date
            current_payments = self.load_payments()
            if current_payments:
                self.calculator_object['payments'] = current_payments
                if "output" in self.calculator_object:
                    self.calculator_object['output']['filters'].append(
                        'payment')

    def get_calculator_v1(self):
        constants = self.disbursement['calculator_config']['constants']
        constants['periodos_constant'] = self.disbursement['periods']
        constants['capital_constant'] = float(self.disbursement['principal'])

        self.calculator_object["constants"] = [constants]
        self.calculator_object["period"] = self.disbursement['calculator_config']['period']
        self.calculator_object["output"] = self.disbursement['calculator_config']['output']
        self.calculator_object["applications"] = [
            {
                'item': 0,
                'id': self.disbursement['uuid'],
                'capital': float(self.disbursement['principal']),
                'date': (str(self.disbursement['plan_start_date'])
                         .split(" ")[0])
            }
        ]
        self.application_identifier = self.calculator_object[
            'applications'][0]['id']
        self.tax_value = self.calculator_object['constants'][0]['iva_constant'] * 100

    def get_calculator_v2(self):
        constants = {}
        info_constants = self.disbursement['calculator_config']['constants']
        info_payments = self.disbursement['calculator_config'].get(
            "payment", {})

        if not info_payments:
            raise PaymentConfNotFound

        charges_date = self.specific_date
        if self.disbursement and self.disbursement.plan_start_date:
            charges_date = str(self.disbursement.plan_start_date).split(" ")[0]

        # TODO missing get charges updated from credit request
        for key, value in info_constants.items():
            constants[key] = [{
                "value": value,
                "date": charges_date
            }]

        self.calculator_object["constants"] = constants
        self.calculator_object["application"] = {
            'item': 0,
            'id': self.disbursement['uuid'],
            'capital': float(self.disbursement['principal']),
            'date': (str(self.disbursement['plan_start_date'])
                     .split(" ")[0]),
            'pay_day': info_payments["pay_day"],
            'cut_day': info_payments["cut_day"],
            'quotas': self.disbursement['periods'],
            'float_limit': info_payments["float_limit"],
            'amortization_type': info_payments["amortization_type"]
        }

        self.application_identifier = self.calculator_object[
            'application']['id']
        self.tax_value = self.calculator_object['constants']['iva'] * 100

    def load_payments(self):
        payments = self._amortized_payments()
        if not payments:
            return
        current_payments = []
        for key, pay in enumerate(payments):
            if float(pay['original_amount']) <= 0:
                continue

            single_pay = {
                'item': key,
                'id': pay['uuid'],
                'amount': float(pay['original_amount']),
                'date': pay['date_at']
            }
            current_payments.append(single_pay)
        return current_payments

    def _end_of_day(self, date):
        return '{} 23:59:59'.format(date)

    def _calculate(self):
        url = recursive_get(settings.SOURCES,
                            'CALCULATOR.amortization',
                            default=False
                            )

        self.use_payment_plan_url = False if self.use_payment_plan_url in [
            '0', 0, False, 'False'] else True

        if self.use_payment_plan_url:
            logger.info("Usando URL del payment Plan")
            url = recursive_get(settings.SOURCES,
                                'CALCULATOR.payment_plan',
                                default=False
                                )
        headers = {
            'Content-Type': 'application/json'
        }
        try:
            if self.log_cal_sentry:
                data_error = "Data to calculator {} disbursement:uuid {}".format(
                    str(self.calculator_object),
                    self.disbursement['uuid']
                )
                logger.info(data_error)
            response = requests.post(
                url,
                json=self.calculator_object,
                headers=headers
            )
            if response.status_code == 500 or response.status_code == 400:
                error = "error: {} data send {}".format(
                    str(response.text),
                    str(self.calculator_object)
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
                str(self.calculator_object)
            )
            logger.error(error)

            if self.raise_error:
                raise RuntimeError(error)
            self.error_ms_calculator = error
            return {}

        except ValueError as e:
            error = 'Calculator error {} data send: {}'.format(
                e, self.calculator_object
            )
            logger.error(error)

            if self.raise_error:
                raise CalculatorError
            self.error_ms_calculator = error
            return {}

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
        payment_plan = result['data']['quota'][self.disbursement['uuid']]
        if not formatted:
            return payment_plan

        formatted_quotas = []
        for number, quota in payment_plan.items():
            number = int(number)
            init_date = None
            if number == 0:
                init_date = meta_date(self.disbursement['plan_start_date'],
                                      date_format=True)
            else:
                quota_before_date = payment_plan[str(
                    number - 1)]['daypay']['date']
                init_date = str(parse_date(quota_before_date,
                                           no_time=True
                                           ) + datetime.timedelta(days=1))
            single_quota = {
                'uuid': str(uuid.uuid4()),
                'quota_number': number + 1,
                'charges': quota.get("paymentplan", {}),
                'start_date': init_date,
                'payment_date': quota['daypay']['date'],
                'is_late': None,
                'late_till': None,
                'deleted_at': None
            }
            formatted_quotas.append(single_quota)

        return formatted_quotas

    def accumulated(self, formatted=False):
        result = self.result
        accumulated_till_now = result['data']['total']['0']
        if not formatted:
            return accumulated_till_now

        accumulated = self._format_details(accumulated_till_now, 'accumulated')
        result = {}
        capital_key = accumulated_till_now['capital']
        result['last_quota_capital'] = capital_key.get('vencido', 0)
        result['quota_capital'] = capital_key['cuota']
        result['total_capital'] = capital_key['vigente']
        result['readable_charges'] = accumulated['readable_charges']

        return result

    def payment_cascade(self, formatted=True):

        result = self.result
        payments = []
        if 'payment' not in result['data']:
            return payments
        payments_cascade = result['data']['payment'][self.application_identifier]

        if not formatted:
            return payments_cascade

        current_payments = self.load_payments()
        if not current_payments:
            return []

        last_payment = current_payments[-1:]
        detail_of_last_payment = payments_cascade[last_payment[0]['id']]

        result = self._format_details(detail_of_last_payment, 'cascade')
        result['last_quota_capital'] = detail_of_last_payment[
            'capital'].get('vencido', False)
        result['quota_capital'] = detail_of_last_payment['capital']['cuota']
        result['total_capital'] = detail_of_last_payment['capital']['vigente']
        result['capital_paid'] = detail_of_last_payment['capital']['cascade']

        return result

    def _format_details(self, charges, accumulated_or_cascade):
        charges_configuration = self.calculations_config[
            'charges_configuration']
        taxes_types = self.calculations_config['taxes_types']
        if not charges_configuration:
            return charges

        charges_detail = []
        readable_charges = {}
        charges_total = 0
        taxes_total = 0
        for charge_name, values in charges.items():
            if charge_name == "cobranza":
                continue
            if charge_name not in charges_configuration:
                continue

            readable_charges[charge_name] = {}
            charge_resume = {
                'code': charge_name,
                'name': charges_configuration[charge_name]['name'],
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

            for tax in taxes_types:
                has_iva = charges_configuration[charge_name]['has_iva']

                if has_iva and isinstance(values, dict) and tax in values:
                    tax_object = {
                        'code': tax,
                        'name': tax,
                        'tax': self.tax_value,
                        'base': values[accumulated_or_cascade],
                        'val': values[f'{tax}_{accumulated_or_cascade}'],
                    }
                    charge_resume['taxes'].append(tax_object)
                    charge_resume['total_taxes'] += tax_object['val']
                    charge_resume['total'] += tax_object['val']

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
        result = self.result
        payments = []
        if 'payment' in result['data']:
            payments = result['data']['payment'][self.application_identifier]
        return payments

    def payment_plan(self):
        result = self.result
        return result['data']['quota'][self.application_identifier]

    def to_pay_at_date(self):
        result = self.result
        return result['data']['total']['0']['daypay']

    def quotas_capital_and_payments_capital(self):
        data = {
            'capital_paid_till_now': 0,
            'covered_quotas_capital': 0
        }
        current_payments = self._amortized_payments()
        if not current_payments:
            raise data  # NOSONAR

        saved_quotas = self.disbursement.quotas
        if not saved_quotas:
            raise data  # NOSONAR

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

    # Custom methods defined by product----------------------------------------

    def disbursement_get_grace_period(self):
        first_app = DisbursementQuerySet.find_all({
            "contact_id": self.contact.get("id"),
            'product_id': self.disbursement['product_id'],
            "flow_state__in": [
                DisbursementStatus.PAID.value,
                DisbursementStatus.COMPLETED.value
            ]
        }).first()
        if first_app:
            self.calculator_object["grace_period_start_date"] = str(
                first_app.plan_start_date).split(" ")[0]

    def disbursement_get_exception_date(self):
        dates = {
            'exceptionDate': None,
        }
        # 1-If there is no app, the date is the realization of the current app
        application_before_current = DisbursementQuerySet.find_before_current({
            'contact_id': self.contact["id"],
            'product_id': self.disbursement['product_id'],
            'created_at__lte': self.disbursement['created_at']
        })

        if not application_before_current:
            return dates

        use_case_exception_date = CalculateExceptionDate()
        dates = use_case_exception_date.calculate(
            application_before_current,
            self.disbursement,
        )
        date = None
        if "applications" in self.calculator_object \
            and self.calculator_object[
                "applications"]:

            date = self.calculator_object[
                "applications"][0].get("date", None)

        exception_date = str(dates.get("exceptionDate")).split(" ")[0]
        self.calculator_object["exceptionDate"] = exception_date

        if (date and exception_date) and exception_date < date:
            self.calculator_object["exceptionDate"] = date

        return dates

    def get_info_meta_calculate(self):
        return {
            "paymentPlan": self.payment_plan(),
            "paymentsDone": self.payments(),
            "todayToPay": self.to_pay_at_date()
        }


class CalculateExceptionDate:
    def calculate(self,
                  disbursement_before_current: object,
                  disbursement: object):
        """[summary]

        Args:
            disbursement_before_current (object): [description]
            disbursement (object): [description]

        Returns:
            [Dict]: {
                exceptionDate: "YYY-MM-DD"
                }
        """

        dates = {
            "exceptionDate": str(disbursement_before_current.plan_finish_date)
        }
        disbursement_before_current_quotas = disbursement_before_current.quotas

        if not disbursement_before_current_quotas:
            return dates

        payments = PaymentsQuerySet.find_all({
            "disbursement_id": str(disbursement_before_current.id)
        })

        if payments:
            last_payment = payments[0]
            date_payment = last_payment.get("date_at")

            # GET quota nearest to  payment_date
            nearest_date_quota = dictionary_nearest_date(
                disbursement_before_current_quotas,
                date_payment, "payment_date")

            if disbursement_before_current\
                    .flow_state == DisbursementStatus.PAID.value:
                dates["exceptionDate"] = nearest_date_quota.get("payment_date")

            finish_date = str(disbursement["plan_finish_date"])

            if not finish_date:
                periods_to_days = 0

                if disbursement["period_type"] == "custom":
                    period_length = (
                        disbursement["calculator_config"].get('constants')
                        .get('period_length_constant', 0))

                    periods_to_days = period_length * disbursement["periods"]
                else:
                    period_type = disbursement["period_type"]
                    key = f"{period_type}.days"
                    periods_to_days = disbursement["periods"] * recursive_get(
                        settings.PERIODICITY, key)

                finish_date = parse_date(
                    str(disbursement["plan_start_date"])
                ) + datetime.timedelta(days=periods_to_days)

            if str(dates['exceptionDate']) > str(finish_date):
                dates['exceptionDate'] = str(finish_date)

        return dates


class CreateOrUpdatePrepaidItem:
    def run(self,
            disbursement: object,
            data: dict,
            scope: str,
            prepaid_by_date: str = '',
            ) -> dict:
        """[summary]

        Args:
            disbursement (object): [description]
            data (dict): {
                    "scope": "prepaid",
                    "name": "name",
                    "value": 1,
                    "description": "description",
                    "binded_to": "YYYY-MM-DD",
                    "code": 1,
                    "meta_info": "meta_info"
                }
            scope (str): scope

        Returns:
            Object Prepaid
        """

        if scope not in settings.SCOPES_ALLOWED:
            raise ScopeNotFound

        query = {
            "disbursement_id": str(disbursement.id)
        }

        existing_prepaid = PrepaidQuerySet.find(
            query, prepaid_by_date
        )
        if not existing_prepaid:
            items = {
                scope: [data]
            }
            record = {
                "uuid": str(uuid.uuid4()),
                "disbursement_id": str(disbursement.id),
                "items": items
            }
            PrepaidQuerySet.save_record(record)

        else:
            items = ast.literal_eval(str(existing_prepaid.get("items")))
            existing_item = recursive_get(items, scope, [])

            item_exist = next((
                item for item in existing_item if item[
                    "name"] == data["name"]), None)

            if not item_exist:
                existing_item.append(data)

            items[scope] = existing_item
            query = {
                "disbursement_id": str(disbursement.id)
            }
            data_update = {
                "items": items
            }

            return PrepaidQuerySet.update(query, data_update)
