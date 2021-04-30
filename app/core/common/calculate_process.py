import requests
import datetime
import uuid
import ast
from operator import itemgetter

from constants_and_utils.utils.helpers import recursive_get
from app.core.common.utils import dictionary_nearest_date, get_now
from app.core.common.helpers import get_base_records

from config import settings
from app.core.common.utils import parse_date
from app.core.common.enums import DisbursementStatus
from app.core.common.infraestructure.queryset import (
    PaymentsQuerySet, DisbursementQuerySet, PrepaidQuerySet,
    CreditLinesQuerySet,
    ProductsQuerySet,
)
from app.core.common.exceptions import (
    ScopeNotFound,
    CalculatorError,
    ContactNotFound,
    ProductConfigNotFound
)


class CalculateProcess:
    def __init__(self, **args):
        self.contact = args.get('contact')
        self.product = args.get('product')
        self.disbursement = args.get('disbursement')
        self.calculations_config = args.get('calculations_config')
        self.specific_date = args.get('specific_date', None)
        self.calculator_object = None
        self.result = None
        self.quotas = None
        self.charges_detail = None
        self.accumulated_charges = None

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

    # Methods related with the calculation itself------------------------------
    def _initialization(self):
        constants = self.disbursement['calculator_config']['constants']
        constants['periodos_constant'] = self.disbursement['periods']
        constants['capital_constant'] = self.disbursement['principal']

        self.calculator_object = {
            'constants': [constants],
            'period': self.disbursement['calculator_config']['period'],
            'output': self.disbursement['calculator_config']['output'],
            'user': {
                'id': self.contact['uuid'],
                'name': self.contact['name'],
            },
            'product': {
                'id': self.product['uuid'],
                'name': self.product['name'],
            },
            'applications': [
                {
                    'item': 0,
                    'id': self.disbursement['uuid'],
                    'capital': self.disbursement['principal'],
                    'date': (str(self.disbursement['plan_start_date'])
                             .split(" ")[0])
                }
            ]
        }
        if self.specific_date:
            self.calculator_object['specific_date'] = self.specific_date
            current_payments = self.load_payments()
            if current_payments:
                self.calculator_object['payments'] = current_payments
                self.calculator_object['output']['filters'].append('payment')

    def load_payments(self):
        # when the new column is in the mysql db then filter by that column
        query = {
            'application_id': str(self.disbursement['id'])
        }
        payments_created_at = self._end_of_day(self.specific_date)
        payments = PaymentsQuerySet.find(payments_created_at, query)
        if not payments:
            return
        current_payments = []
        for key, pay in enumerate(payments):
            single_pay = {
                'item': key,
                'id': pay['uuid'],
                'amount': int(float(pay['original_amount'])),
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
        headers = {
            'Content-Type': 'application/json'
        }
        try:
            response = requests.post(
                url,
                json=self.calculator_object,
                headers=headers
            )
            if response.status_code == 500:
                raise CalculatorError

            self.result = response.json()
            response.raise_for_status()

        except requests.exceptions.RequestException as e:
            error = 'calculator error: {}, message: {}'.format(
                e,
                e.response.text
            )
            raise Exception(error)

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
                init_date = self.disbursement['plan_start_date']
            else:
                quota_before_date = payment_plan[str(
                    number - 1)]['daypay']['date']
                init_date = str(parse_date(quota_before_date,
                                           no_time=True
                                           ) + datetime.timedelta(days=1))
            single_quota = {
                'uuid': str(uuid.uuid4()),
                'quota_number': number + 1,
                'charges': quota['paymentplan'],
                'start_date': init_date,
                'payment_date': quota['daypay']['date'],
                'is_late': None,
                'late_till': None
            }
            formatted_quotas.append(single_quota)

        return formatted_quotas

    def accumulated(self, formatted=False):
        result = self.result
        accumulated_till_now = result['data']['total']['0']
        if not formatted:
            return accumulated_till_now

        result = self._format_details(accumulated_till_now, 'accumulated')
        result['last_quota_capital'] = accumulated_till_now[
            'capital']['vencido']
        result['quota_capital'] = accumulated_till_now['capital']['cuota']
        result['total_capital'] = accumulated_till_now['capital']['vigente']

        return result

    def payment_cascade(self, formatted=True):

        result = self.result
        payments = []
        if 'payment' not in result['data']:
            return payments
        application_identifier = self.calculator_object[
            'applications'][0]['id']
        payments_cascade = result['data']['payment'][application_identifier]

        if not formatted:
            return payments_cascade

        current_payments = self.load_payments()
        if not current_payments:
            return []

        last_payment = current_payments[-1:]
        detail_of_last_payment = payments_cascade[last_payment[0]['id']]

        result = self._format_details(detail_of_last_payment, 'cascade')
        result['last_quota_capital'] = detail_of_last_payment[
            'capital']['vencido']
        result['quota_capital'] = detail_of_last_payment['capital']['cuota']
        result['total_capital'] = detail_of_last_payment['capital']['vigente']

        return result

    def _format_details(self, charges, accumulated_or_cascade):
        tax_value = self.calculator_object[
            'constants'][0]['iva_constant'] * 100
        charges_configuration = self.calculations_config[
            'charges_configuration']
        taxes_types = self.calculations_config['taxes_types']
        if not charges_configuration:
            return charges

        charges_detail = []
        charges_total = 0
        taxes_total = 0
        for charge_name, values in charges.items():
            if charge_name not in charges_configuration:
                continue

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

            for tax in taxes_types:
                has_iva = charges_configuration[charge_name]['has_iva']

                if has_iva and isinstance(values, dict) and tax in values:
                    tax_object = {
                        'code': tax,
                        'name': tax,
                        'tax': tax_value,
                        'base': values[accumulated_or_cascade],
                        'val':  values[f'{tax}_{accumulated_or_cascade}'],
                    }
                    charge_resume['taxes'].append(tax_object)
                    charge_resume['total_taxes'] += tax_object['val']
                    charge_resume['total'] += tax_object['val']

            taxes_total += charge_resume['total_taxes']
            charges_total += charge_resume['total']
            charges_detail.append(charge_resume)

        final_object = {
            'charges_total': charges_total,
            'charges_detail': charges_detail,
            'taxes_total': taxes_total
        }

        return final_object

    # Methods related with the raw response------------------------------------

    def payments(self):
        result = self.result
        payments = []
        if 'payment' in result['data']:
            application_identifier = self.calculator_object[
                'applications'][0]['id']
            payments = result['data']['payment'][application_identifier]
        return payments

    def payment_plan(self):
        result = self.result
        application_identifier = self.calculator_object[
            'applications'][0]['id']
        return result['data']['quota'][application_identifier]

    def to_pay_at_date(self):
        result = self.result
        return result['data']['total']['0']['daypay']

    # Custom methods defined by product----------------------------------------

    def disbursement_get_grace_period(self):
        first_app = DisbursementQuerySet.find_all({
            "contact_id": self.contact.get("id")
        }).first()

        # if first_app:
        #    self.calculator_object["grace_period_start_date"] = str(
        #       first_app.plan_start_date)
        return

    def disbursement_get_exception_date(self):
        dates = {
            'exceptionDate': None,
        }
        # 1-If there is no app, the date is the realization of the current app
        application_before_current = DisbursementQuerySet.find_before_current(
            {'contact_id': self.contact.get("id"),
             'created_at__lt': self.disbursement['created_at']}
        )
        if not application_before_current:
            return dates

        use_case_exception_date = CalculateExceptionDate()
        dates = use_case_exception_date.calculate(
            application_before_current,
            self.disbursement,
        )

        self.calculator_object["exceptionDate"] = str(dates.get(
            "exceptionDate"))

        return dates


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
            "exceptionDate": disbursement_before_current.plan_finish_date
        }
        disbursement_before_current_quotas = disbursement_before_current.quotas

        if not disbursement_before_current_quotas:
            return dates

        start_date = disbursement.plan_start_date
        payments = PaymentsQuerySet.find_all({
            "application_id": str(disbursement_before_current.id)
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

            finish_date = disbursement.plan_finish_date

            if not finish_date:
                key = f"{disbursement.period_type}.days"
                periods_to_days = disbursement.periods * recursive_get(
                    settings.PERIODICITY, key)

                finish_date = parse_date(
                    disbursement.plan_start_date,
                    True) + datetime.timedelta(
                        days=periods_to_days)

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
            existing_prepaid = PrepaidQuerySet.save_record(record)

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


class HandlePaymentsToReleaseCapital:
    def run(self,
            contact_id: str,
            disbursements: list = None
            ):
        # Default values
        self.contact_id = contact_id
        self.disbursements = disbursements
        self.contact = None

        # Make steps
        self.__valide_contact()
        if not self.contact:
            raise ContactNotFound

        self.credict_lines = CreditLinesQuerySet.filter_records({
            "contact_id": self.contact_id
        })

        self.__close_disbursement_if_any()
        self.__read_payments_and_update_balance()
        self.__active_products_if_balance_is_correct()
        self.__block_or_unblock_product_if_late()

    def __valide_contact(self):
        self.contact, _, _ = get_base_records({'contactId': self.contact_id})

    def __close_disbursement_if_any(self):
        # TODO Is it necessary to iterate on credit lines?
        query = {
            "uuid__in": self.disbursements
        }
        if not self.disbursements:
            query = {
                "contact_id": self.contact_id,
                "is_active": True,
                "flow_state__in": [DisbursementStatus.COMPLETED.value]
            }

        query_disbursements = DisbursementQuerySet.find_all(query)
        for disbursement in query_disbursements:
            self.__close_disbursement_if_payment_is_completed(disbursement)
            # TODO
            # $this->markQuotaPaidIfAny();
            # $this->updateDaysLate($today);
            # $this->notifyQuotaPaid();

    def __close_disbursement_if_payment_is_completed(self,
                                                     disbursement: object):
        capital_sum = PaymentsQuerySet.payments_capital_sum({
            "application_id": str(disbursement.id)
        })

        debit = disbursement["principal"] - capital_sum
        application_tolerance = recursive_get(
            settings.TOLERANCE_VALUES,
            'applicationTolerance'
        )
        if debit >= application_tolerance:
            record = {
                'id': str(disbursement.id)
            }
            data_to_update = {
                'flow_state': DisbursementStatus.PAID.value,
            }
            DisbursementQuerySet.update(record, data_to_update)

    def __read_payments_and_update_balance(self):

        for credict_line in self.credict_lines:
            product_id = credict_line.get("product_id", None)
            query = {
                "contact_id": self.contact_id,
                "is_active": True,
                "product_id": product_id,
                # TODO ADD state OPEN ¿?
                "flow_state__in": [DisbursementStatus.COMPLETED.value]
            }
            principal_amount_sum = 0
            capital_item_payment_sum = 0

            active_open_disbursement = DisbursementQuerySet.find_all(query)

            for disbursement in active_open_disbursement:

                payment_to_capital = PaymentsQuerySet.payments_capital_sum({
                    "application_id": str(disbursement.id)
                })

                principal_amount_sum += float(disbursement.principal)

                capital_item_payment_sum += payment_to_capital

            amount_allowed = credict_line["amount_allowed"]
            balance = principal_amount_sum - capital_item_payment_sum
            enabled = (
                amount_allowed - principal_amount_sum) + \
                capital_item_payment_sum

            product = ProductsQuerySet.find({"uuid": product_id})
            # TODO vidate release_capital
            if enabled < 0:
                enabled = 0

            balance_tolerance = recursive_get(
                settings.TOLERANCE_VALUES,
                'balanceTolerance'
            )
            if balance < balance_tolerance:
                balance = amount_allowed

            new_contact_amount_data = {
                "balance": balance,
                "amount_enabled": round(enabled / 100) * 100
            }
            query_credict = {
                "uuid": credict_line["uuid"]
            }

            CreditLinesQuerySet.update(
                query_credict,
                new_contact_amount_data
            )

    def __active_products_if_balance_is_correct(self):
        number_products_allowed = len(self.credict_lines)
        number_products_with_correct_balance = 0
        uuid_credicts = []

        for credict_line in self.credict_lines:
            uuid_credicts.append(credict_line["uuid"])
            if credict_line["balance"] == 0:
                number_products_with_correct_balance += 1

        if number_products_with_correct_balance == number_products_allowed:

            new_contact_amount_data = {
                "is_active": True,
            }
            CreditLinesQuerySet.update_multiples_by_uuid(
                uuid_credicts,
                new_contact_amount_data
            )

    def __block_or_unblock_product_if_late(self):
        for credict_line in self.credict_lines:
            product_id = credict_line.get("product_id", None)
            query = {
                "contact_id": self.contact_id,
                "is_active": True,
                "product_id": product_id,
                "flow_state__in": [DisbursementStatus.COMPLETED.value]
            }

            late_disbursements = []
            disbursements = DisbursementQuerySet.find_all(query)

            for disbursement in disbursements:
                quotas = disbursement.quotas
                if quotas:
                    late_disbursements = list(map(itemgetter('uuid'), filter(
                        lambda quota: quota["is_late"] == True, quotas)))

            data_to_update = {
                "is_blocked": len(late_disbursements) > 0
            }
            query_credict = {
                "uuid": credict_line["uuid"]
            }

            CreditLinesQuerySet.update(
                query_credict,
                data_to_update
            )
