import uuid
import json
import math
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    PaymentRequestQuerySet,
    PaymentMethodsQuerySet,
    ApplicationFreezesSqlQuerySet,
)
from app.core.common.utils import (
    get_now,
    get_end_current_day
)
from app.core.common.utils import parse_date
from app.core.common.exceptions import (
    DisbursementState,
    KeysNotMatch,
    CreditLineNotFound,
    CreditLineNotActive,
    CreditLineBlocked,
    BlockingState,
    IncorrectAmount,
    InsufficientFunds,
    IncorrectNumberPeriods,
    IncorrectRequestPeriods,
    DisbursementNotBelong,
    DataRequredBank
)
from app.core.common.calculate_process import (
    CalculateProcess,
    CalculateExceptionDate,
)
from app.core.disbursement_request.transition_process import TransitionProcess
from app.core.common.helpers import get_base_records, validate_keys_in_dict
from app.core.common.infraestructure.utils import (
    disbursement_utils,
    credit_line_utils
    )
from app.core.common.enums import DisbursementStatus
from app.core.credit_line.handlers import CreditLineHandler
from datetime import datetime


class DisbursementHandler:
    @staticmethod
    def payment_plan(params, data):
        _, product, _ = get_base_records(params)
        calculations_config = ProductsQuerySet.get_calculation_config(product)
        contact_id = data.get('contactId')
        contact = {}
        if contact_id is not None:
            contact, _, _ = get_base_records({'contactId': contact_id})
        else:
            contact = {
                'uuid': 0,
                'name': 'payment-plan'
            }

        # Because at this point the disbursement does not exist in database
        # we need to simulate a disbursement
        start_date = str(parse_date(data.get('startDate'), True))
        disbursement = {
            "item": 0,
            "id": 6,
            "uuid": str(uuid.uuid4()),
            "principal": data.get('principalAmount'),
            "plan_start_date": start_date,
            "periods": data.get('numberOfPeriods'),
            'calculator_config': {
                'constants': json.loads(product['constants']),
                'period': json.loads(product['period']),
                'output': json.loads(product['output']),
            },
        }

        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement
        )

        calculate_instance.process()
        payment_plan = calculate_instance.payment_plan()

        return payment_plan

    @staticmethod
    def is_open(params, data):
        contact, product, _ = get_base_records(params)
        disbursements = DisbursementHandler \
            .hasOpenApplications(product, contact)
        return {'open_disbursements': disbursements}

    @staticmethod
    def is_active(params, data):
        contact, product, _ = get_base_records(params)
        query_active_disbursements = {
            'contact_id': contact['id'],
            'product_id': product['uuid'],
            'is_active': True
        }
        order_by = '-created_at'
        disbursements = DisbursementQuerySet \
            .find_order(query_active_disbursements, order_by)

        if not disbursements:
            return {'active_disbursements': None}

        active_disbursements = disbursement_utils \
            .json_disbursements(disbursements)
        return {'active_disbursements': active_disbursements}

    @staticmethod
    def create_disbursement(params, data):
        contact, product, _ = get_base_records(params)
        principal_Amount = data.get('principalAmount')
        number_periods = data.get('numberOfPeriods')
        credit_line = CreditLineHandler \
            .get_credit_line(contact['id'], product['uuid'])
        DisbursementHandler \
            .check_product_rules(credit_line, principal_Amount, number_periods)
        disbursements = DisbursementHandler \
            .hasOpenApplications(product, contact)

        if disbursements:
            return disbursements
        # TODO cretiline is associated by product_id but productsAPI
        # doesnt have product id so we need that the service gives
        # an id in order to compare creditline rules.
        # in the meantime create an application

        disbursement_data = {
            'uuid': str(uuid.uuid4()),
            'contact_id': contact['id'],
            'product_id': product['uuid'],
            'credit_line_id': "soon",
            'policies': "we need that products api give us this key",
            'flow_state': "disbursement-request-init",
            'flow_state_reason': "disbursement request creation",
            'request_date': str(parse_date(data.get('startDate'), True)),
            'plan_start_date': str(parse_date(data.get('startDate'), True)),
            'plan_finish_date': None,
            'quotas': {},
            'calculator_config': {
                'constants': json.loads(product['constants']),
                'period': json.loads(product['period']),
                'output': json.loads(product['output']),
            },
            'contact_bank': {},
            'contact_forms': {},
            'principal': data.get('principalAmount'),
            'periods': data.get('numberOfPeriods'),
            'period_type': json.loads(product['period']).get('type', ''),
            'days_late': 0,
            'is_active': 'true',
            'created_at': get_now(),
            'updated_at': get_now(),
            'deleted_at': None
        }

        record = DisbursementQuerySet.save_record(disbursement_data)
        return record

    @staticmethod
    def get_disbursement(params):
        contact, product, _ = get_base_records(params)
        defaultPerPage = 15
        defaultPage = 5

        credit_line = CreditLineHandler \
            .get_credit_line(contact['id'], product['uuid'])
        if not credit_line:
            raise CreditLineNotFound

        str_state = params.get('params').get('states')
        disbursed = params.get('params').get('disbursed')
        perPage = int(params.get('params').get('perPage', defaultPage))
        perPage = perPage if perPage > 0 else defaultPerPage
        pageNumber = int(params.get('params').get('pageNumber', defaultPage))
        pageNumber = pageNumber if pageNumber > 0 else defaultPage

        withCalculations = params.get('params').get('withCalculations', True)
        if(withCalculations and
           params.get('params').get('withCalculations').lower() == "false"):
            withCalculations = False

        disbursed_query = {
                'contact_id': contact['id'],
                'product_id': product['uuid']
                }

        if disbursed:
            array_dates = json.loads(disbursed)
            init_date = array_dates[0]
            init_date = init_date = datetime.strptime(init_date, "%Y-%m-%d")
            end_date = (datetime.strptime(array_dates[1], "%Y-%m-%d")
                        if len(array_dates) > 1
                        else datetime.now())
            disbursed_query['plan_start_date__gte'] = init_date
            disbursed_query['plan_start_date__lte'] = end_date

        if str_state:
            array_states = json.loads(str_state)
            disbursed_query['flow_state__in'] = array_states
        else:
            disbursed_query['is_active'] = True

        #disbursements = DisbursementQuerySet.find_all(disbursed_query)

        offset = (page_number - 1) * per_page
        disbursements = DisbursementQuerySet.find_pagination()

        import pdb; pdb.set_trace()
        return disbursement_utils.json_disbursements(disbursements)

    @staticmethod
    def check_product_rules(credit_line, principal_amount, number_of_periods):
        principal_amount = int(principal_amount)
        number_of_periods = int(number_of_periods)
        if not credit_line:
            raise CreditLineNotFound
        if not credit_line_utils.valid_is_active(credit_line):
            raise CreditLineNotActive
        if not credit_line_utils.valid_state(credit_line):
            raise BlockingState(credit_line.state)
        if credit_line_utils.valid_is_blocked(credit_line):
            raise CreditLineBlocked
        if principal_amount <= 0:
            raise IncorrectAmount(principal_amount)
        amount_enabled = int(credit_line.amount_allowed)
        remaining_funds = amount_enabled - principal_amount
        if remaining_funds < 0:
            raise InsufficientFunds
        if number_of_periods <= 0:
            raise IncorrectNumberPeriods(number_of_periods)
        if not credit_line_utils \
                .valid_max_quotas_allowed(credit_line, number_of_periods):
            raise IncorrectRequestPeriods(number_of_periods)

    @staticmethod
    def hasOpenApplications(product, contact):
        # product_transitions=ProductsQuerySet.get_transitions_config(product)
        # Here must go the method or query that returns the
        # states of the product considered open

        product_transitions = ProductsQuerySet.get_is_open_state(product)
        query_disbursements = {
            'contact_id': contact['id'],
            'product_id': product['uuid'],
            'is_active': True,
            'flow_state__in': product_transitions
        }
        order_by = '-created_at'
        disbursements = DisbursementQuerySet \
            .find_order(query_disbursements, order_by)

        if not disbursements:
            return None

        return disbursement_utils.json_disbursements(disbursements)

    @staticmethod
    def change_state(params: dict, data: dict) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'contactId': '111',
                        'disbursedId':'b3f5c7ac-3482-41f6-a997-e89f3e1a9726',
                        'state': 'disbursement-request-completed'
                        }

                data (dict): Example
                    ::
                        {
                            "reason: "reason"
                        }
            Returns:
                object disbursement or error
        """
        _, _, disbursement = get_base_records(params)
        _, product, _ = get_base_records(
            {'productId': disbursement['product_id']})
        product_transitions = ProductsQuerySet.get_transitions_config(product)
        transition_processor = TransitionProcess(
            data=data,
            params=params,
            disbursement=disbursement,
            transitions=product_transitions,
            product=product
        )

        result = transition_processor.run()

        return result

    @staticmethod
    def get_payments_by_client(params: dict) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'contactId': '111',
                        'params' (dict) Optional: {
                           perPage (int): Maximum records per page
                           pageNumber (int): page required,
                           paid_at (list): 0 and 1 on the list.
                        }
                    }
            Returns:
                Dict with response or error
        """
        # 1 - Find contact ----------------------------------------------------
        contact, _, _ = get_base_records(
            {
                'contactId': params.get("contactId", "")
            }
        )

        # 2 - Find applications (disbursement) by contact_id  -----------------
        query_disbursements = {
            "contact_id": contact.get("id")
        }

        credit_line_uid = params.get("params", {}).get("credit_line_id", None)
        if credit_line_uid:
            query_disbursements["credit_line_id"] = credit_line_uid

        disbursements = DisbursementQuerySet.find_all(
            query_disbursements
        )
        disbursements_ids = [str(
            dusbursement.id) for dusbursement in disbursements]

        # 3 - Build response --------------------------------------------------
        params["disbursements_ids"] = disbursements_ids
        info_payments = PaymentsQuerySet.find_payments_by_disbursements_ids(
            params)
        list_paymests = []

        for payment in info_payments.get("payments", []):

            payment_request = PaymentRequestQuerySet.find({
                "id": payment["payment_request_id"]
            })

            payment_methods = PaymentMethodsQuerySet.find({
                "id": payment_request.get("payment_method_id", 0)
            })
            data_payment = {
                "id": payment["id"],
                "application": payment["application_id"],
                'pay_at': payment["date_at"],
                'amount': payment["original_amount"],
                'capital': payment["capital"],
                'totalCharges': payment["total_charges"],
                'chargesDetail': payment["meta_charges"],
                'balance': recursive_get(
                    json.loads(payment["meta_calculate"]),
                    "todayToPay.total",
                    default=0
                ),
                'paymentGateway': payment_methods.get("name", "")
            }
            list_paymests.append(data_payment)

        return {
            'payments': list_paymests,
            'pagination': {
                'totalRecords': info_payments.get("total_record", 0),
                'totalPages': info_payments.get("total_pages", 0),
                'perPage': info_payments.get("per_page", 0),
                'pageNumber': info_payments.get("page_number", 0)
            },
        }

    @staticmethod
    def update_calculator_configuration(params, data):
        contact, _, disbursement = get_base_records(params)
        if disbursement.contact_id != contact["id"]:
            raise DisbursementNotBelong
        if disbursement.flow_state == DisbursementStatus.PAID.value:
            raise DisbursementState(DisbursementStatus.PAID.name)

        data_update = []
        for key, values in data.items():
            if key == "constants":
                data_constants = data["constants"]
                product_constants = disbursement.calculator_config["constants"]
                constants = data_constants.keys() & product_constants.keys()
                if not constants:
                    continue
                constants.add('fng_type')
                info_update = dict((constant_key, constant_value)
                                   for constant_key, constant_value
                                   in (data_constants.items())
                                   if constant_key in constants
                                   and not isinstance(constant_value, str))

                field_query = "set__calculator_config__constants"
                query_update = disbursement_utils \
                    .query_update_calculator_config(field_query, info_update)
                disbursement_update = DisbursementQuerySet \
                    .update({'uuid': disbursement.uuid}, query_update)
                data_update = disbursement_update \
                    .calculator_config["constants"]

        if not data_update:
            raise KeysNotMatch

        return data_update

    @staticmethod
    def get_calculator_configuration(params, data):
        contact, _, disbursement = get_base_records(params)
        if disbursement.contact_id != contact["id"]:
            raise DisbursementNotBelong

        resultingData = {}
        for key, value in disbursement.calculator_config.items():
            if key == "constants":
                resultingData[key] = value

        return resultingData

    @staticmethod
    def get_amount_to_pay(params: dict, data: dict = {}) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'contactId' str: '111',
                        'disbursedId' str: '111',
                        'request dict:{} not required
                    }
                data: {
                    "specificDate: "2020-12-01"
                }
            Returns:
                Dict with response or error
        """
        contact, _, disbursement = get_base_records(params)
        if str(disbursement.contact_id) != str(params.get("contactId", {})):
            raise DisbursementNotBelong

        specific_date = recursive_get(data, "specificDate", default="")

        use_case_credit_amortization = CreditAmortizationCalculate()
        result = use_case_credit_amortization.handle(
            disbursement, contact, specific_date)

        # TODO update response when you have the product version
        return {
            'application': "$app",
            'result': {
                'credit': [],
                'to_pay': [],
                'still_owed': []
            }
        }

    @staticmethod
    def update_bank_info(params: dict, data: dict = {}) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'contactId' str: '111',
                        'disbursedId' str: '111',
                    }
                data dict: {
                    "bank_name: "",
                    "account_type: "",
                    "account_num: "",
                }
            Returns:
                Dict with response or error
        """
        contact, _, disbursement = get_base_records(params)
        if str(disbursement.contact_id) != str(params.get("contactId", {})):
            raise DisbursementNotBelong

        list_keys = ["bank_name", "account_type", "account_num"]
        erros, info_bank = validate_keys_in_dict(data, list_keys, True)

        if erros:
            raise DataRequredBank

        record = {
            'id': str(disbursement.id)
        }
        data_to_update = {
            'contact_bank': info_bank,
        }

        DisbursementQuerySet.update(record, data_to_update)

        return {
            'message': "data saved successfully",
        }

    @staticmethod
    def forms(params, data):
        contact, _, disbursement = get_base_records(params)
        forms = data['forms']
        if not disbursement_utils.valid_contact(contact['id'], disbursement):
            raise DisbursementNotBelong
        states = [
            DisbursementStatus.PAID,
            DisbursementStatus.COMPLETED
            ]
        valid_state = disbursement_utils.valid_state(states, disbursement)
        if valid_state:
            raise DisbursementState(valid_state)

        record = {
            'id': str(disbursement.id)
        }
        data_to_update = {
            'contact_forms': forms,
        }

        DisbursementQuerySet.update(record, data_to_update)
        return {
            'message': "data saved successfully",
        }


class CreditAmortizationCalculate:

    def handle(self,
               disbursement: object,
               contact: dict,
               specific_date: str = None,
               allow_number_of_payments: int = None):

        self.product_version = "1"  # TODO Not exits in mongo
        self.allow_number_of_payments = allow_number_of_payments
        self.disbursement = disbursement
        self.contact = contact
        self.data = []
        self.user_payments = []
        self.date = specific_date if \
            specific_date else str(get_now(no_time=True))

        query = {"application_id": str(disbursement.id)}
        freezed_record = ApplicationFreezesSqlQuerySet.check_if_exist(
            query, self.date)

        self.data = {
            "specificDate": freezed_record.get("frozen_at", self.date)
        }

        self.get_payments()
        self.payment_simulation_calculator()

    def get_payments(self):
        query = {
            'application_id': str(self.disbursement.id)
        }
        payments_created_at = get_end_current_day()
        payments = PaymentsQuerySet.find(
            str(payments_created_at), query)

        for payment in payments:
            payment_request = PaymentRequestQuerySet.find({
                "id": payment.get("payment_request_id", "")
            })
            date_to_calculate = payment_request.get("freezed_on", None)
            if not date_to_calculate:
                date_to_calculate = payment.get("date_at")

            self.user_payments.append({
                "paymentId": payment.get("uuid"),
                "PaymentDate": date_to_calculate,
                "PaymentAmount": payment.get("original_amount")
            })

        if self.user_payments:
            self.data["userPayments"] = self.user_payments

            if self.allow_number_of_payments:
                self.data["userPayments"] = self.user_payments[:int(
                    self.allow_number_of_payments)]

    def payment_simulation_calculator(self):
        dusbursement_before_current = DisbursementQuerySet.find_before_current(
            contact_id=str(self.contact.get("id")),
            created_at__lt=str(self.disbursement.created_at)
        )
        if not dusbursement_before_current:
            return {
                "exceptionDate": None
            }

        use_case_exception_date = CalculateExceptionDate()
        dates = use_case_exception_date.calculate(
            dusbursement_before_current,
            self.disbursement,
        )
        exception_date = dates.get("exceptionDate", None)
        if exception_date and exception_date > self\
                .disbursement.plan_start_date:
            self.data["exceptionDate"] = exception_date
            # TODO
            # calculatorVersion
            # calculatorVersion inputDataSetUp
            # RETURN  calculatorVersion
            return "calculatorVersion"

        return exception_date
