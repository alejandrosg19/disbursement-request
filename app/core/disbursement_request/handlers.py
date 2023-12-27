import os
import uuid
import bson
import json
import falcon
import importlib
import operator
import datetime
from os import environ
from config import logger
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import wait
from operator import itemgetter
from app.core.common import utils
from app.core.common.infraestructure.s3_service_provider import S3ServiceProvider
from config import settings
from bson.objectid import ObjectId
from app.core.common.utils import validate_bool
from app.core.common.enums import DisbursementStatus
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.helpers import get_base_records, validate_keys_in_dict
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    PaymentRequestSqlQuerySet,
    PrepaidQuerySet,
    CreditLinesQuerySet,
    ContactsModelQuerySet,
    CreditRequestQuerySet,
    PaymentMethodsSqlQuerySet,
    TmpDataQuerySet
)
from app.core.common.infraestructure.credit_process import CreditProccess
from app.core.payments.release_capital import ReleaseCapital
from app.core.common.utils import (
    get_now,
    get_date_from_str,
    validate_date,
    format_mongo_object,
    check_email,
    parse_date,
    format_quotas,
    last_day_month
)
from app.core.common.helpers import format_quotas_calculator
from app.core.common.exceptions import (
    DisbursementState,
    KeysNotMatch,
    CreditLineNotFound,
    CreditRequestNotFound,
    CreditLineNotActive,
    CreditLineBlocked,
    BlockingState,
    IncorrectAmount,
    InsufficientFunds,
    IncorrectNumberPeriods,
    IncorrectRequestPeriods,
    DisbursementNotBelong,
    DataRequiredBank,
    NotFileProof,
    NotOrdinaryProduct,
    ScopeNotFound,
    DataRequredPrepaid,
    ProductConfigNotFound,
    DisbursementNotAllowForgiven,
    ExceedsAllowedForgiven,
    InvalidEmail,
    CreditRequestMissingTransitions,
    ProductNotBelongUuidCompany,
    DateCombinationError,
    RangeNeeded,
    QueryRequiredParams,
    FutureDatedDisbursement,
    DisbursementDatePriorOneAlreadyActive,
    ContactNotFound,
    DisbursementNotFound,
    DataRequredContactOrCredit
)
from app.core.disbursement_request.helpers import (
    validate_format_date,
    rename_and_add_key_in_list_of_dict,
    Paginator,
    add_last_day
)

from app.core.common.calculate_process import (
    CalculateProcess,
    CreateOrUpdatePrepaidItem
)
from app.core.disbursement_request.transition_process import TransitionProcess
from app.core.common.infraestructure.utils import (
    disbursement_utils,
    credit_line_utils
)
from app.core.common.enums import ResourcesCalculator
from app.core.credit_line.handlers import CreditLineHandler
from app.core.common.services import DispersionApi

GENERAL_MESSAGE_DATA_SAVED = "data saved successfully"
GENERAL_STRING_FORMATTING = "{}-{}"
OPERATION_ALLOWED = {
    '>': operator.gt,
    '>=': operator.ge,
    '<': operator.lt,
    '<=': operator.le
}


class DisbursementHandler:
    @staticmethod
    def payment_plan(params: dict, data: dict, calculations_config: dict = None) -> dict:
        _, product, _ = get_base_records({'productId': params['productId']})
        iva_device = data.get("deviceIva", None)

        contact = {
            "id": 0,
            "uuid": 0,
            "name": "payment plan"
        }

        if params['contactId'] not in [0, '0']:
            contact, _, _ = get_base_records(params)

        if not calculations_config:
            calculations_config = ProductsQuerySet.get_calculation_config(
                product)

        calculator_values = calculations_config.get('calculator_values', {})
        charges_prepaid = calculations_config.get('charges_prepaid', {})
        calculator_values['constants'] = {
            key: (int(value) if isinstance(
                value, str) and value.isdigit() else value)
            for (key, value) in calculator_values['constants'].items()
        }
        start_date = str(parse_date(data.get('startDate'), True))

        principal_amount = int(float(data.get('principalAmount')))

        disbursement_data = {
            "uuid": str(uuid.uuid4()),
            "uid": disbursement_utils.get_random_number(9, DisbursementQuerySet),
            "product_id": product.uuid,
            "principal": principal_amount,
            "original_principal": principal_amount,
            "plan_start_date": start_date,
            "periods": int(data.get('numberOfPeriods')),
            "contact_id": '0',
            'calculator_config': {
                'constants': calculator_values.get('constants', {}),
                'period': calculator_values.get('period', {}),
                'output': calculator_values.get('output', {}),
                'product': calculator_values.get('product', {}),
                'charges_prepaids': charges_prepaid,
            },
            'flow_state': 'request-init',
            'concept': 'simulate_disbursement',
            'created_at': start_date
        }
        version_calculator = calculations_config.get("version_information", {})
        if version_calculator:
            disbursement_data[
                "calculator_config"][
                    "version_calculator"] = version_calculator

            charges = calculations_config.get("charges", {}, )
            disbursement_data[
                "calculator_config"]["charges"] = charges

        disbursement = DisbursementQuerySet.save_record(disbursement_data)

        product_transitions = {
            "request-init": {
                "to": {
                    "request-ready-to-disburse": {
                        "before": {
                            "actions": {
                                "load_prepaids": []
                            }
                        }
                    },
                }
            }
        }

        transition_processor = TransitionProcess(
            data={},
            params={'state': 'request-ready-to-disburse'},
            disbursement=disbursement,
            transitions=product_transitions,
            product=product
        )

        transition_processor.run()
        _, _, disbursement_update = get_base_records(
            {'disbursedId': disbursement['uuid']})

        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement_update,
            log_cal_sentry=True,
            use_payment_plan_url=True,
            specific_date=get_now(True),
            endpoint=ResourcesCalculator.PAYMENT_PLAN.value,
            iva_device=iva_device
        )

        _ = calculate_instance.process()
        payment_plan = calculate_instance.payment_plan()

        if not payment_plan:
            payment_plan = calculate_instance.result['payment_plan']

        # Search prepaids______________________________________
        prepaids = PrepaidQuerySet.find(
            {'disbursement_id': str(disbursement_update['id'])})

        return {
            'prepaids': prepaids.get('items', {}).get('prepaid', []),
            'calculator_config': disbursement_data["calculator_config"]["constants"],
            'payment_plan': payment_plan
        }

    @staticmethod
    def payment_plan_by_credit_line(data: dict, credit_line_id: str) -> dict:

        credit_line = CreditLinesQuerySet \
            .get_by_line({'uid': credit_line_id, 'deleted_at': None})

        if not credit_line:
            raise CreditLineNotFound

        credit_request = CreditRequestQuerySet \
            .find({
                "code": credit_line.credit_request_id
            })

        if not credit_request:
            raise CreditRequestNotFound

        params = {
            "productId": credit_line.product_id,
            "contactId": 0
        }
        return DisbursementHandler.payment_plan(
            params=params,
            data=data,
            calculations_config=credit_request.product_config["calculator_config"]
        )

    @staticmethod
    def payment_plan_by_credit_request(data: dict, credit_request_code: str) -> dict:

        credit_request = CreditProccess.find_and_save_credit_request(
            credit_request_code)

        params = {
            "productId": credit_request.product_uuid,
            "contactId": 0
        }
        calculations_config = credit_request.product_config["calculator_config"]
        constants = credit_request.product_config.get(
            'calculator_config').get('calculator_values').get('constants')
        start_date = data.get('startDate', None) if data else None

        if not start_date:
            start_date = utils.short_date(credit_request.created_at)

        data_to_send = {
            "principalAmount": constants.get('capital_constant'),
            "numberOfPeriods": constants.get('periodos_constant'),
            "startDate": start_date
        }

        return DisbursementHandler.payment_plan(
            params=params,
            data=data_to_send,
            calculations_config=calculations_config
        )

    @staticmethod
    def is_open(params: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'productId' str: '111'
                }
            data (dict): Example{
            }
        Returns:
            dict
        """
        contact, product, _ = get_base_records(params)
        disbursements = DisbursementHandler \
            .has_open_applications(product, contact)
        return {'open_disbursements': disbursements}

    @staticmethod
    def is_active(params: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'productId' str: '111'
                }
            data (dict): Example{
            }
        Returns:
            dict
        """
        contact, product, _ = get_base_records(params)
        query_active_disbursements = {
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid']),
            'is_active': True
        }
        order_by = '-created_at'
        disbursements = DisbursementQuerySet \
            .find_order(query_active_disbursements, order_by)

        if not disbursements:
            return {'active_disbursements': {}}

        active_disbursements = disbursement_utils \
            .get_json_disbursements(disbursements)
        return {'active_disbursements': active_disbursements}

    @staticmethod
    def create_disbursement(params: dict, data: object) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'productId' str: '111'
                }
            data (dict): Example{
                'startDate': '2021-03-26',
                'principalAmount': '1010101',
                'numberOfPeriods': '10'
                'concept': Optional str,
                'metaInfo': Optional str,
            }

        Returns:
            dict
        """

        contact, product, _ = get_base_records(params)
        principal_amount = int(data.get('principalAmount'))
        number_periods = int(data.get('numberOfPeriods'))

        credit_line = CreditLineHandler.get_credit_line(
            contact['id'],
            product['uuid']
        )

        if not credit_line:
            raise CreditLineNotFound

        _ = CreditProccess.find_and_save_credit_request(
            credit_line.credit_request_id)

        DisbursementHandler.check_product_rules(
            credit_line,
            principal_amount,
            number_periods
        )
        disbursements = DisbursementHandler.has_open_applications(
            product,
            contact
        )

        if disbursements:
            return disbursements

        start_date = DisbursementHandler.check_disbursement_start_date(
            product,
            contact,
            data.get('startDate')
        )

        _ = DisbursementHandler.take_amount_from_enabled(credit_line,
                                                         principal_amount)

        credit_configuration = CreditRequestQuerySet \
            .get_credit_configuration(credit_line)

        uid = disbursement_utils.get_random_number(9, DisbursementQuerySet)

        disbursement_data = {
            'uid': str(uid),
            'uuid': str(uuid.uuid4()),
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid']),
            'credit_line_id': str(credit_line.id),
            'policies': "we need that products api give us this key",
            'flow_state': DisbursementStatus.INIT.value,
            'flow_state_reason': "disbursement request creation",
            'request_date': start_date,
            'plan_start_date': start_date,
            'plan_finish_date': None,
            'quotas': [],
            'calculator_config': {
                'constants': credit_configuration['constants'],
                'period': credit_configuration['period'],
                'output': credit_configuration['output'],
                'product': credit_configuration['product'],
                'payment': credit_configuration['payment'],
                'version_calculator': credit_configuration['version_calculator'],
                'charges_prepaids': credit_configuration['charges_prepaid'],
                'charges': credit_configuration['charges']
            },
            'contact_bank': {},
            'contact_forms': {},
            'principal': data.get('principalAmount'),
            'original_principal': data.get('principalAmount'),
            'periods': data.get('numberOfPeriods'),
            'period_type': credit_configuration['period'].get('type', ''),
            'days_late': 0,
            'is_active': 'true',
            'concept': data.get('concept', None),
            'meta_info': data.get('metaInfo', None),
            'otp_code': data.get("otp_code", None),
            'created_at': get_now(),
            'updated_at': get_now(),
            'deleted_at': None,
            'closed_at': None
        }

        result = DisbursementQuerySet.save_record(disbursement_data)
        DisbursementHandler.clean_data_of_line_in_redis(str(
            credit_line.id))
        return {disbursement_data["uuid"]: disbursement_utils
                .clear_information(result)}

    @staticmethod
    def check_disbursement_start_date(product: dict, contact: dict,
                                      start_date: str = None) -> str:
        if not start_date:
            start_date = get_now()

        if start_date > get_now():
            raise FutureDatedDisbursement

        query_disbursements = {
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid']),
            'flow_state__nin': [DisbursementStatus.REJECTED.value]
        }
        order_by = '-created_at'

        disbursements = DisbursementQuerySet.find_order(
            query_disbursements,
            order_by
        )

        for disbursement in disbursements:
            disbursement = format_mongo_object(disbursement)
            if start_date < disbursement['plan_start_date'].split(' ')[0]:
                raise DisbursementDatePriorOneAlreadyActive

        return start_date

    @staticmethod
    def check_product_rules(credit_line: object, principal_amount: float,
                            number_of_periods: int):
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
    def has_open_applications(product: dict, contact: dict) -> dict:
        product_transitions = ProductsQuerySet.get_is_open_state(product)

        query_disbursements = {
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid']),
            'is_active': True,
            'flow_state__in': product_transitions
        }
        order_by = '-created_at'
        disbursements = DisbursementQuerySet \
            .find_order(query_disbursements, order_by)
        if not disbursements:
            return {}

        return disbursement_utils.get_json_disbursements(disbursements)

    @staticmethod
    def take_amount_from_enabled(credit_line: object, amount_requested: float):
        amount_enabled = float(credit_line.amount_enabled)
        new_amount = amount_enabled - amount_requested

        if new_amount < 0:
            raise ExceedsAllowedForgiven(amount_enabled, amount_requested)

        record = {
            'id': credit_line.id
        }
        balance = int(credit_line.balance) + amount_requested
        data = {
            'amount_enabled': new_amount,
            'balance': balance
        }
        CreditLinesQuerySet.update(record, data)
        return balance

    @staticmethod
    def clean_data_of_line_in_redis(credit_line_id: str):
        keys_to_delete = [
            f"credit_line_{credit_line_id}",
            f"purchase_process_credit_line_{credit_line_id}"
        ]
        for key_to_delete in keys_to_delete:
            TmpDataQuerySet.delete_record({
                "key": {
                    '$regex': f'{key_to_delete}*'
                }
            })

    @staticmethod
    def get_disbursement(params: dict) -> dict:
        """
        Method GET -> params by URL
        Args:
            GET
            'params': dict of params: {
                "contactId": b0acbf4d-7b19-484c-a04f-ef04f37916f4,
                "productId": b3f5c7ac-3482-41f6-a997-e89f3e1a9726,
                "states": ["disbursement-request-init"],
                "disbursed":  ["2019-06-10"] or  ["2019-06-10","2019-10-06"],
                "perPage": 15,
                "pageNumber": 1,
                "Method GET -> params for URL": True
                },
        }
        Returns:
            {
                "applicatios": [
                    {
                        "aplication": {info of application}
                        "paymentsOnDb": {payments of application},
                        "extra_charges": {prepaids of application},
                        "paymentPlan": {info payment plan},
                        "paymentsDone": {info payments done},
                        "todayToPay": {info of the day to pay},
                        "chargesBeingCharged": {info chargesBeingcharged},
                    }
                ],
                "resume": {
                        "last_quota": "",
                        "total": "",
                        "value": "",
                        "meta": {},
                }
                "product": {
                        "id": "",
                },
                "credit_line": {
                        "uid": "",
                },
                "pagination": {
                        "count": 2,
                        "lastPage": 1,
                        "perPage": 15,
                        "currentPage": 1,
                        "total": 2
                    },
                "allstates": [
                        "credit-request-disbursement-completed",
                        "credit-request-paid",
                        "disbursement-request-init"
                ]
            }
        """
        contact, product, _ = get_base_records(params)
        query_credit_line = {
            'contact_id': contact['id'],
            'product_id': product['uuid'],
            'is_active': True,
            'deleted_at': None
        }
        if not params.get('validate_credit_line', True):
            query_credit_line.pop("is_active")

        credit_line = CreditLinesQuerySet.get_by_line(query_credit_line)

        if not credit_line:
            raise CreditLineNotFound

        params = params.get("params", {})
        str_state = params.get('states', "")
        disbursed = params.get('disbursed', "")
        debt_date = params.get('debtDate', "")
        id_disbursement = params.get('idDisbursement', "")

        with_calculations = params.get('withCalculations', True)
        log_cal_sentry = params.get('logCalSentry', False)
        check_states_in_cal = params.get('checkStatesInCal', False)
        validate_in_redis = validate_bool(params.get('validateRedis', True))
        cut_day_consultation = validate_bool(
            params.get('cutDayConsultation', False))
        key_process_redis = DisbursementHandler.build_key_process_credit_line(
            credit_line.id, params
        )

        disbursement_storage = (
            DisbursementHandler.validate_disbursement_in_redis(key_process_redis))

        if disbursement_storage and validate_in_redis:
            return disbursement_storage

        if (with_calculations and str(params.get('withCalculations'))
           .lower() == "false"):
            with_calculations = False

        disbursed_query = {
            'contact_id': str(contact['id']),
            'product_id': str(product['uuid'])
        }

        if id_disbursement:
            if ObjectId.is_valid(id_disbursement):
                disbursed_query['id'] = id_disbursement
            else:
                disbursed_query['uid'] = id_disbursement

        if disbursed:
            array_dates = (json.loads(disbursed)
                           if isinstance(disbursed, str) else disbursed)
            init_date = array_dates[0]

            if len(array_dates) > 1:
                if debt_date:
                    end_date = debt_date
                else:
                    end_date = array_dates[1]
            else:
                end_date = get_now()

            disbursed_query['plan_start_date__gte'] = '{} {}'.format(
                init_date,
                recursive_get(settings.START_AND_END_TIME, 'inicialTime')
            )
            disbursed_query['plan_start_date__lte'] = '{} {}'.format(
                end_date,
                recursive_get(settings.START_AND_END_TIME, 'endTime')
            )

        elif debt_date:
            disbursed_query['plan_start_date__lte'] = '{} {}'.format(
                debt_date,
                recursive_get(settings.START_AND_END_TIME, 'endTime')
            )

        array_states = {}
        if str_state:
            array_states = (json.loads(str_state)
                            if isinstance(str_state, str) else str_state)
            disbursed_query['flow_state__in'] = array_states
        else:
            disbursed_query['is_active'] = True

        info_disbursements = DisbursementQuerySet.find_and_return_paginator(
            params,
            disbursed_query
        )

        return DisbursementHandler.add_additional_information(
            info_disbursements=info_disbursements,
            product=product,
            with_calculations=with_calculations,
            contact=contact,
            credit_line=credit_line,
            debt_date=debt_date,
            log_cal_sentry=log_cal_sentry,
            check_states_in_cal=check_states_in_cal,
            key_process_redis=key_process_redis,
            cut_day_consultation=cut_day_consultation
        )

    @staticmethod
    def add_additional_information(**kwargs):
        info_disbursements = kwargs.get("info_disbursements", None)
        product = kwargs.get("product", None)
        with_calculations = kwargs.get("with_calculations", None)
        contact = kwargs.get("contact", None)
        debt_date = kwargs.get("debt_date", None)
        credit_line = kwargs.get("credit_line", None)
        log_cal_sentry = kwargs.get("log_cal_sentry", None)
        raise_error = kwargs.get("raise_error", True)
        check_states_in_cal = kwargs.get("check_states_in_cal", False)
        cut_day_consultation = kwargs.get("cut_day_consultation", False)
        key_process_redis = kwargs.get("key_process_redis")

        applications_payments = []
        itemized_charges = {}
        resume = {
            'last_quota': 0,
            'total': 0,
            'value': 0,
            'meta': {}
        }
        single_application = {}
        prepaids = None
        items_disbursement_to_exclude = [
            "request_date",
            "updated_at",
            "contact_id",
            "product_id",
            "credit_line_id"
        ]
        items_quotas_to_exclude = [
            "deleted_at"
        ]
        info_bank_origen = {}
        first_bank = []
        if environ.get('FLAG_GET_INFO_ORIGIN_BANK', None):
            company = product.company.get(
                "uuid", None)

            data = DispersionApi.get_origin_bank(company)
            origin_banks = data.get("data", [])

            if origin_banks:
                first_bank = [
                    d for d in origin_banks
                    if d['deleted_at'] is None
                ]

            if first_bank:
                info_bank_origen["name"] = first_bank[0].get("name")
                info_bank_origen["account_type"] = first_bank[0].get(
                    "account_type")
                info_bank_origen["account"] = first_bank[0].get("account")

        total_purchases = len(info_disbursements.get("disbursements", []))
        if info_disbursements['disbursements']:
            calculations_config = ProductsQuerySet \
                .get_calculation_config(product)

            futures = []
            info_futures = {}
            with ThreadPoolExecutor(max_workers=settings.NUMBER_THREADS_FOR_MULTITASKING) as executor:
                for disbursement in info_disbursements['disbursements']:
                    calculate_instance = None

                    if with_calculations and (
                            disbursement.flow_state
                            in settings.DISBURSEMENT_STATES_TO_CONSULT_CALCULATOR or check_states_in_cal):
                        calculate_instance = CalculateProcess(
                            contact=contact,
                            product=product,
                            calculations_config=calculations_config,
                            disbursement=disbursement,
                            specific_date=debt_date if debt_date else get_now(
                                True),
                            log_cal_sentry=log_cal_sentry,
                            raise_error=raise_error,
                            cut_day_consultation=cut_day_consultation
                        )
                        future = executor.submit(calculate_instance.process)
                        futures.append(future)
                        info_futures.update({disbursement.uuid: future})

                wait(futures)
                for disbursement in info_disbursements['disbursements']:
                    single_application = {}
                    calculate_instance = None
                    if info_futures.get(disbursement.uuid, None):
                        calculate_instance = info_futures[
                            disbursement.uuid].result()

                    disbursement.quotas = format_quotas(disbursement.quotas,
                                                        items_quotas_to_exclude)
                    single_application['disbursement'] = (
                        format_mongo_object(disbursement,
                                            items_disbursement_to_exclude))
                    payment_bucket = environ.get('AWS_PAYMENT_BUCKET')
                    for key in single_application['disbursement']['payments_plan']:
                        key['link'] = S3ServiceProvider.get_link(
                            key['link'], payment_bucket, 40000)
                    query = {'disbursement_id': str(disbursement.id)}
                    payments = PaymentsQuerySet.find_all(query)
                    single_application['paymentsOnDb'] = DisbursementHandler \
                        .get_formatted_payments(payments)
                    prepaids = PrepaidQuerySet.find(query)
                    single_application['extra_charges'] = (
                        prepaids['items']['prepaid'] if prepaids else [])
                    single_application['paymentPlan'] = calculate_instance \
                        .payment_plan() if calculate_instance else {}
                    single_application['paymentsDone'] = calculate_instance \
                        .payments() if calculate_instance else []
                    single_application['todayToPay'] = calculate_instance \
                        .to_pay_at_date() if calculate_instance else {}
                    single_application[
                        'chargesBeingCharged'] = calculate_instance \
                        .accumulated(formatted=True) if calculate_instance else {}

                    if info_bank_origen:
                        single_application['disbursement'][
                            "contact_bank"]["origin_bank_name"] = info_bank_origen.get(
                                "name", "N/A")

                        single_application['disbursement'][
                            "contact_bank"]["origin_account_type"] = info_bank_origen.get(
                                "account_type", "N/A")

                        single_application['disbursement'][
                            "contact_bank"]["origin_account_num"] = info_bank_origen.get(
                                "account", "N/A")

                    if single_application['chargesBeingCharged']:
                        itemized_charges = DisbursementHandler.sum_of_charges_itemized(
                            single_application['chargesBeingCharged'], itemized_charges)

                    today_to_pay = (single_application['todayToPay']
                                    if single_application['todayToPay'] else {})

                    resume['last_quota'] += (0 if 'last_quota' not in today_to_pay
                                             else today_to_pay['last_quota'])
                    resume['total'] += (0 if 'total' not in today_to_pay
                                        else today_to_pay['total'])
                    resume['value'] += (0 if 'value' not in today_to_pay
                                        else today_to_pay['value'])
                    applications_payments.append(single_application)
                resume['meta'] = itemized_charges

        response = {
            'credit_line': credit_line.uid if credit_line else None,
            'total_purchases': total_purchases,
            'disbursements': applications_payments,
            'resume': resume,
            'pagination': info_disbursements['pagination']
        }
        # save response in redis______________________________________________
        DisbursementHandler.save_data_in_redis(
            response, key_process_redis)

        if not response['credit_line']:
            response.pop('credit_line')

        return response

    @staticmethod
    def validate_disbursement_in_redis(
            key_process: str) -> object:

        storage_disbursement = TmpDataQuerySet.get_record({
            "key": key_process
        })
        if not storage_disbursement:
            return None
        return storage_disbursement if isinstance(
            storage_disbursement, dict) else json.loads(
                storage_disbursement)

    @staticmethod
    def save_data_in_redis(
            data: dict,
            key_process: str):

        if not key_process:
            return

        TmpDataQuerySet.delete_record({
            "key": key_process
        })
        TmpDataQuerySet.save_record({
            "key": key_process,
            "data": data
        })

    @staticmethod
    def delete_data_in_redis(
            key_process: str):

        if not key_process:
            return

        for id_process in key_process:
            TmpDataQuerySet.delete_record({
                "key": id_process
            })

    @staticmethod
    def build_key_process_credit_line(
            credit_line_id: str,
            params: dict):

        str_key = ""

        for param in params:
            if param not in settings.KEYS_NOT_SAVED_REDIS:
                str_key += "_{}_{}".format(
                    param,
                    params[param]
                )

        key_process = "credit_line_{}_{}".format(
            str(credit_line_id),
            str_key
        ).replace(' ', '')

        return key_process

    @staticmethod
    def sum_of_charges_itemized(charges: dict, itemized_charges: dict) -> dict:
        for key, value in charges.items():
            if not isinstance(value, dict):
                if key in itemized_charges:
                    itemized_charges[key] += value
                else:
                    itemized_charges[key] = value
                continue

            if key not in itemized_charges:
                itemized_charges[key] = {}

            for charge, amount in value.items():
                for concept, value in amount.items():
                    if charge not in itemized_charges[key]:
                        itemized_charges[key][charge] = {}
                    if concept not in itemized_charges[key][charge]:
                        itemized_charges[key][charge][concept] = value
                    else:
                        itemized_charges[key][charge][concept] += value

        return itemized_charges

    @staticmethod
    def get_formatted_payments(payments: list) -> list:
        json_payments = []
        for pay in payments:
            meta_calculate = PaymentsQuerySet.get_meta(pay['meta_calculate'])
            meta_calculate = utils.bytes_to_json(meta_calculate)
            meta_charges = PaymentsQuerySet.get_meta(pay['meta_charges'])
            meta_charges = utils.bytes_to_json(meta_charges)
            payment_gateway = None
            if pay['payment_request_id'] != 'None':
                payment_request = PaymentRequestSqlQuerySet \
                    .find({'id': pay['payment_request_id']})

                if payment_request.get("payment_method_id", None):
                    payment_method = PaymentMethodsSqlQuerySet \
                        .find({'id': payment_request['payment_method_id']})
                    payment_gateway = payment_method.get(
                        "name") if payment_method else "-"

            data = {
                'id': pay['id'],
                'pay_at': str(pay['date_at']),
                'amount': round(float(pay['original_amount']), 2),
                'capital': round(float(pay['capital']), 2),
                'total_charges': round(float(pay['total_charges']), 2),
                'charges_detail': meta_charges,
                'balance': (meta_calculate['todayToPay']['total']
                            if 'total' in meta_calculate.get(
                                "todayToPay", {}) else 0),
                'paymentGateway': payment_gateway
            }
            json_payments.append(data)
        return json_payments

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
                            "reason: "reason",
                            "startDate: "2021-12-31",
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
        transition_processor.run()
        _, _, disbursement = get_base_records(params)
        return disbursement

    @staticmethod
    def change_state_for_line(params: dict, data: dict) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'creditLineId': '111',
                        'state': 'disbursement-request-completed'
                        }

                data (dict): Example
                    ::
                        {
                            "startDate: "2021-12-31",
                        }
            Returns:
                object disbursement or error
        """

        credit_line_id = params.get('creditLineId')
        query = {}

        if bson.objectid.ObjectId.is_valid(credit_line_id):
            query['id'] = credit_line_id
        else:
            query['uid'] = credit_line_id

        credit_line = CreditLinesQuerySet.find(query)
        if not credit_line:
            raise CreditLineNotFound

        disbursement = DisbursementQuerySet.find(
            {'credit_line_id': str(credit_line.id)})

        if not disbursement:
            raise DisbursementNotFound

        _, product, _ = get_base_records(
            {'productId': credit_line.product_id})

        if product.product_type['slug'].lower() != settings.NAME_PRODUCT_ORDINARY:
            raise NotOrdinaryProduct

        params_change_state = {
            'contactId': credit_line.contact_id,
            'disbursedId': disbursement.uid,
            'state': params.get('state'),
        }

        result = DisbursementHandler.change_state(params_change_state, data)
        _, disbursement, _ = get_base_records(
            {'disbursedId': disbursement.uuid})
        return format_mongo_object(result)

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
            disbursement.id) for disbursement in disbursements]

        # 3 - Build response --------------------------------------------------
        params["disbursements_ids"] = disbursements_ids
        info_payments = PaymentsQuerySet.find_payments_by_disbursements_ids(
            params)

        list_payments = DisbursementHandler.format_payments(
            info_payments.get("payments", []),
            disbursements)

        return {
            'payments': list_payments,
            'pagination': {
                'totalRecords': info_payments.get("total_record", 0),
                'totalPages': info_payments.get("total_pages", 0),
                'perPage': info_payments.get("per_page", 0),
                'pageNumber': info_payments.get("page_number", 0)
            },
        }

    @staticmethod
    def format_payments(payments: list, disbursements: list) -> list:
        list_paymests = []
        payment_request = None
        meta_request = None

        for payment in payments:
            if int(float(payment['original_amount'])) <= 0:
                continue

            if (not payment_request or (
                payment_request and payment_request.get(
                    'id', None) != payment[
                    "payment_request_id"])):
                payment_request = PaymentRequestSqlQuerySet.find({
                    "id": payment["payment_request_id"]
                })

                if not payment_request:
                    continue

                meta_request = PaymentRequestSqlQuerySet.get_meta(
                    {"id": payment["payment_request_id"]}, 'meta_request')

            payment_methods = PaymentMethodsSqlQuerySet.find({
                "id": payment_request.get("payment_method_id", 0)
            })

            meta_calculate = PaymentsQuerySet.get_meta(
                payment['meta_calculate'])
            info_meta_calculate = utils.bytes_to_json(meta_calculate)

            meta_charges = PaymentsQuerySet.get_meta(payment['meta_charges'])
            inf_meta_charges = utils.bytes_to_json(meta_charges)

            balance = 0
            if info_meta_calculate:
                balance = recursive_get(
                    info_meta_calculate,
                    "todayToPay.total",
                    default=0
                )

            uid_application = [
                str(app.uid) for app in disbursements
                if str(app.id) == payment["disbursement_id"]
            ][0]

            data_payment = {
                "id": payment["id"],
                "uuid": payment["uuid"],
                "application": payment["disbursement_id"],
                "meta_calculate": payment["meta_calculate"],
                "meta_charges": payment["meta_charges"],
                "uid_application": uid_application,
                'pay_at': str(meta_request['date']),
                'amount': round(float(payment['original_amount']), 2),
                'capital': round(float(payment['capital']), 2),
                'total_charges': round(float(payment['total_charges']), 2),
                'charges_detail': inf_meta_charges,
                'balance': balance,
                'paymentGateway': payment_methods.get("name", "")
            }
            list_paymests.append(data_payment)

        return list_paymests

    @staticmethod
    def update_calculator_configuration(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'disbursementId' str: '111'
                }
            data (dict): Example{
                "constants": {
                    "administracion_constant": "",
                    "tecnologia_constant": "",
                    "seguro_constant": "",
                    "interes_constant": "",
                    "iva_constant": "",
                    }
            }

        Returns:
            dict
        """
        contact, _, disbursement = get_base_records(params)
        if disbursement.contact_id != contact["id"]:
            raise DisbursementNotBelong
        if disbursement.flow_state == DisbursementStatus.PAID.value:
            raise DisbursementState(DisbursementStatus.PAID.name)

        data_update = []
        for key, _ in data.items():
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
                                   if constant_key in constants and not isinstance(constant_value, str))

                field_query = "set__calculator_config__constants"
                query_update = disbursement_utils \
                    .query_update_calculator_config(field_query, info_update)
                disbursement_update = DisbursementQuerySet \
                    .update({'id': str(disbursement.id)}, query_update)
                data_update = disbursement_update \
                    .calculator_config["constants"]

        if not data_update:
            raise KeysNotMatch

        return {"constants": data_update}

    @staticmethod
    def get_calculator_configuration(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'disbursementId' str: '111'
                }
        Returns:
            dict
        """
        contact, _, disbursement = get_base_records(params)
        if disbursement.contact_id != contact["id"]:
            raise DisbursementNotBelong

        resulting_data = {}
        for key, value in disbursement.calculator_config.items():
            if key == "constants":
                resulting_data[key] = value

        return resulting_data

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
        if str(disbursement.contact_id) != str(contact.get("id", {})):
            raise DisbursementNotBelong

        _, product, _ = get_base_records({
            "productId": disbursement.product_id
        })

        calculations_config = ProductsQuerySet.get_calculation_config(product)

        if not calculations_config:
            raise ProductConfigNotFound

        specific_date = recursive_get(
            data, "specificDate", default="")

        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement,
            specific_date=specific_date,
        )

        _ = calculate_instance.process()
        payment_plan = calculate_instance.payment_plan()
        to_pay_at_date = calculate_instance.to_pay_at_date()
        still_owed = calculate_instance.payment_cascade(
            True)
        still_owed = still_owed if still_owed else {}
        charges_details = {
            "chargesDetails": still_owed.get("charges_detail", [])
        }

        return {
            'application': disbursement_utils.
            clear_information(format_mongo_object(disbursement)),
            'result': {
                'credit': payment_plan,
                'to_pay': to_pay_at_date,
                'still_owed': charges_details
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
                    "destination_account_owner_name": "",
                    "destination_bank_key": "",
                    "destination_bank_name": "",
                    "destination_account_type": "",
                    "destination_account_num": "",
                    "origin_bank_name": "",
                    "origin_account_type": "",
                    "origin_account_num": "",
                }
            Returns:
                Dict with response or error
        """
        contact, _, disbursement = get_base_records(params)
        if str(disbursement.contact_id) != str(contact["id"]):
            raise DisbursementNotBelong

        list_keys = [
            "destination_account_owner_name",
            "destination_bank_key",
            "destination_bank_name",
            "destination_account_type",
            "destination_account_num",
            "origin_bank_name",
            "origin_account_type",
            "origin_account_num"
        ]
        erros, info_bank = validate_keys_in_dict(data, list_keys, True)

        if erros:
            raise DataRequiredBank

        record = {
            'id': str(disbursement.id)
        }
        data_to_update = {
            'contact_bank': info_bank,
        }

        DisbursementQuerySet.update(record, data_to_update)

        return {
            'message': GENERAL_MESSAGE_DATA_SAVED,
        }

    @staticmethod
    def forms(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'disbursementId' str: '111'
                }
            data (dict): Example{
                    "forms": {
                        "contact": {},
                        "contact_info": {},
                        "contact_work": {,
                        "extra": {}
                    }
            }

        Returns:
            dict
        """
        contact, _, disbursement = get_base_records(params)
        if 'forms' not in data:
            raise KeysNotMatch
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
            'message': GENERAL_MESSAGE_DATA_SAVED,
        }

    @staticmethod
    def proof(params: dict, data: dict) -> dict:
        """[summary]

        Args:
             params (dict): Example
                ::
                    {
                    'contactId' str: '111'
                    'disbursementId' str: '111'
                }
            data (dict): Example{
                    "proof": "file_to_be_uploaded"
            }

        Returns:
            dict
        """
        if data is None:
            raise NotFileProof

        filename = data.filename

        file_path = os.path.join(
            settings.STORAGE_FOLDER,
            filename
        )
        with open(file_path, 'wb') as file:
            file.write(data.file.read())

        contact, _, disbursement = get_base_records(params)
        if not disbursement_utils.valid_contact(contact['id'], disbursement):
            raise DisbursementNotBelong

        record = {
            'id': str(disbursement.id)
        }
        data = {
            'file': file_path,
            'filename': filename
        }
        disbursement = DisbursementQuerySet.save_meta(
            record, 'disbursement_proof', data)
        os.remove(file_path)

        return {
            'path': disbursement.disbursement_proof
        }

    @staticmethod
    def create_or_update_prepaid(params: dict, data: dict = {}) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'contactId' str: '111',
                        'disbursedId' str: '111',
                    }
                data dict: {
                    "name: "",
                    "value: "",
                    "description: "",
                    "code: "",
                    "binded_to: "",
                    "meta_info: "",
                    "scope: "",
                }
            Returns:
                Dict with response or error
        """

        _, _, disbursement = get_base_records(
            {'disbursedId': params['disbursedId']})

        # Because an user that is not registered yet can ask
        # for a payment plan

        contact = {  # NOSONAR
            "id": 0,
            "uuid": 0,
            "name": "payment plan"
        }

        if params['contactId'] not in [0, '0']:
            contact, _, _ = get_base_records(params)

            if str(disbursement.contact_id) != str(contact['id']):
                raise DisbursementNotBelong

        optional_keys = params.get('optional_keys', [])

        scope = data.get("scope", None)
        if not scope:
            raise ScopeNotFound

        scope = data.get("scope", None)
        if not scope:
            raise ScopeNotFound

        list_keys = ["name", "value",
                     "description", "code",
                     "binded_to", "meta_info"]

        erros, info_prepaid = validate_keys_in_dict(
            data,
            list_keys,
            True,
            optional_keys,
        )

        if erros:
            raise DataRequredPrepaid

        use_case_prepaid_item = CreateOrUpdatePrepaidItem()
        use_case_prepaid_item.run(
            disbursement,
            info_prepaid,
            scope
        )
        return {
            'message': GENERAL_MESSAGE_DATA_SAVED,
        }

    @staticmethod
    def get_companies_disbursements(request: dict) -> dict:
        """[Get disbursements, by companie_uuid-> product_id->disbursement]
        Args:
            request (dict): {
            'companie_uuid': companie_uuid,
            'params': dict of params: {
                "Perpage": 1,
                "page" 1,
                "product" 2647b760-3fa0-4768-a96b-ce8c46a52d8c,
                "state": request-init
                },
        }
        Returns:
            {
                "data": [
                    {
                        "id": "b3f5c7ac-3482-41f6-a997-e89f3e1a9726",
                        "uid": "1",
                        "contact_id": "111",
                        "product_id": "disbursement-request-contract-sign",
                        "version": 13,
                        "value": "null",
                        "periods": 2,
                        "principal": 1010101.0,
                        "plan_finish_date": "",
                        "plan_start_date": "2021-03-16",
                        "is_active": 1,
                        "contact_bank": {
                            "bank_name": "Bancolombia",
                            "account_type": 1,
                            "account_num": 123
                        },
                        "contact_form": null
                    }
                ],
                "pagination": {
                    "count": "",
                    "lastPage": "",
                    "perPage": "",
                    "currentPage": "",
                    "total": ""
                }
            }
        """
        companie_uuid = request.get("companie_uuid", "")
        filters = request.get("params", {})
        product = filters.get("product", "")
        flow_state = filters.get("state", "request_disbursed")

        query = {
            "flow_state": flow_state
        }

        list_uuid_products = ProductsQuerySet.find_product_by_companie(
            companie_uuid
        )

        if product and product in list_uuid_products:
            query["product_id"] = product
        elif not product:
            query["product_id__in"] = list_uuid_products
        else:
            raise ProductNotBelongUuidCompany

        # Info pagination
        info_disbursements = DisbursementQuerySet.find_and_return_paginator(
            filters,
            query
        )
        disbursements = info_disbursements.get("disbursements", None)

        if not disbursements:
            return {
                "data": [],
                "pagination": info_disbursements["pagination"],
            }

        # Data return --------------------------------------------------------
        list_disbursement = []
        for disbursement in disbursements:
            disbursement = format_mongo_object(disbursement)
            if "credit_line_id" not in disbursement:
                continue

            credit_line = CreditLinesQuerySet.find(
                {'id': disbursement['credit_line_id']}
            )

            product_id = disbursement.get("product_id", {})
            info_product = ProductsQuerySet.find({"uuid": product_id})

            contact_id = disbursement.get("contact_id", {})
            info_contact = ContactsModelQuerySet.find({"id": contact_id})

            list_disbursement.append({
                "uid": disbursement.get("uid"),
                "uuid": disbursement.get("uuid"),
                "created_at": disbursement.get("created_at"),
                "contact_document": info_contact.get("document"),
                "product_id": disbursement.get("product_id"),
                "flow_state": disbursement.get("flow_state"),
                "version": (info_product.version if info_product else None),
                "value": disbursement.get("value"),
                "period_type": disbursement.get("period_type"),
                "periods": disbursement.get("periods"),
                "principal": disbursement.get("principal"),
                "original_principal": disbursement.get("original_principal"),
                "plan_finish_date": disbursement.get("plan_finish_date"),
                "plan_start_date": disbursement.get("plan_start_date"),
                "is_active": int(disbursement.get("is_active")),
                "contact_bank": disbursement.get("contact_bank", None),
                "credit_request_code": (
                    credit_line.credit_request_id if credit_line
                    else "-")
            })
        return {
            "data": list_disbursement,
            "pagination": info_disbursements["pagination"],
        }

    @staticmethod
    def get_companie_disbursements_by_state(request: dict) -> dict:
        """[Get disbursements, by companie_uuid-> product_id->disbursement]
        Args:
            request (dict): {
            'companie_uuid': companie_uuid,
            'flow_state': flow_state (slug),
            'params': dict of params: {
                "Perpage": 1,
                "page" 1
                },
        }
        Returns:
            {
                "data": {
                    "microcredito": [
                        {
                            "uid": "2",
                            "state": "disbursement-request-paid",
                            "plan_start_date": "2021-02-15"
                        }
                    ]
                },
                "pagination": {
                    "count": 1,
                    "lastPage": 1,
                    "perPage": 15,
                    "currentPage": 1,
                    "total": 1
                }
        """
        companie_uuid = request.get("companie_uuid", "")
        flow_state = request.get("flow_state", "")

        list_uuid_products = ProductsQuerySet.find_product_by_companie(
            companie_uuid
        )
        params_paginator = request.get("params", {})
        query = {
            "product_id__in": list_uuid_products,
            "flow_state": flow_state,
        }
        date_to = None
        date_from = None

        # format and validete date ----------------------------------------
        get_created_at = request.get("params", {}).get("created_at", None)

        if get_created_at:
            created_at = get_date_from_str(get_created_at)

            date_from = (
                created_at[0] if len(created_at) > 0 and validate_date(
                    created_at[0]) else None
            )
            date_to = (
                created_at[1] if len(created_at) > 1 and validate_date(
                    created_at[1]) else None)

        if date_from:
            query["created_at__gte"] = date_from
        if date_to:
            query["created_at__lte"] = date_to

        info_disbursements = DisbursementQuerySet.find_and_return_paginator(
            params_paginator,
            query
        )
        disbursements = info_disbursements.get("disbursements", [])

        data_response = {}
        for disbursement in disbursements:
            disbursement = format_mongo_object(disbursement)

            product_id = disbursement.get("product_id", "")
            product_info = ProductsQuerySet.find({"uuid": product_id})

            slug = ""
            if product_info:
                slug = product_info.slug

            info_disbursement = {
                "uid": disbursement.get("id"),
                "state": disbursement.get("flow_state", ""),
                "plan_start_date": disbursement.get("plan_start_date", ""),
            }

            data_response[slug] = data_response.get(
                slug, []) + [info_disbursement]

        return {
            "data": data_response,
            "pagination": info_disbursements.get("pagination", ""),
        }

    @staticmethod
    def forgive_disbursement(request: dict) -> dict:
        """[summary]

        Args:
            request (dict): {
                'contactId': '',
                'disbursedId': '',
                'params': {
                    "userId": 1
                }
            }

        Returns:
            dict
        """
        contact, _, disbursement = get_base_records(request)

        if str(disbursement.contact_id) != str(contact.get("id", {})):
            raise DisbursementNotBelong

        _, product, _ = get_base_records({
            "productId": disbursement.product_id
        })

        calculations_config = ProductsQuerySet.get_calculation_config(product)

        if not calculations_config:
            raise ProductConfigNotFound

        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement
        )
        _ = calculate_instance.process()

        to_pay_at_date = calculate_instance.to_pay_at_date()
        total_to_pay = recursive_get(to_pay_at_date, "total", default=0)

        if disbursement.flow_state != DisbursementStatus.COMPLETED.value:
            raise DisbursementNotAllowForgiven

        max_amount_allowed_to_forgive = recursive_get(
            settings.TOLERANCE_VALUES,
            'loanForgiveTolerance',
            default=0
        )
        if total_to_pay > max_amount_allowed_to_forgive:
            raise ExceedsAllowedForgiven

        params = {
            'state': DisbursementStatus.PAID.value,
        }

        product_transitions = ProductsQuerySet.get_transitions_config(product)
        transition_processor = TransitionProcess(
            data={},
            params=params,
            disbursement=disbursement,
            transitions=product_transitions,
            product=product
        )

        # Update status disbursements
        transition_processor.run()

        # Update quotas, credict line and disbirsements
        handle_case = ReleaseCapital()
        handle_case.execute(
            credit_line_id=disbursement.credit_line_id
        )
        return {
            "forgivenAmount": total_to_pay
        }

    @staticmethod
    def find_or_create_contact(request: dict) -> dict:
        """[summary]

        Args:
            request (dict):{
                "document": ""
                "email": ""
                "name": ""
                "custom_identifier": ""
        }

        Raises:
            DataRequredContact:
            InvalidEmail:
            GeneralsDocsTypeNotFound:
            CompanyIdInvalid:
            CompanyNotFound:
            EmailAlreadyRegistered:

        Returns:
            dict: {
                    "data": {
                        "id": "bf588a99-9528-4b48-843e-06ad3b9ca168"
                    }
                }
        """
        if 'email' in request and not check_email(request.get("email")):
            raise InvalidEmail

        request["uuid"] = str(uuid.uuid4())
        contact_info = ContactsModelQuerySet.find({
            "document": request.get("document")
        })

        data_response = {"data": {}}
        if not contact_info:
            # # Store and return data  ----------------------------------
            contact_info = ContactsModelQuerySet.save_record(request)

        data_response["data"]["id"] = contact_info["uuid"]
        return data_response

    @staticmethod
    def get_transitions(credit_request_id: str) -> list:
        credit_request = CreditRequestQuerySet.find({
            'code': credit_request_id
        })
        automatic_transitions = {}

        if credit_request and "product_config" in dir(credit_request):
            automatic_transitions = credit_request.product_config.get(
                "automatic_transitions", {})

        if not automatic_transitions:
            raise CreditRequestMissingTransitions(credit_request_id)

        return automatic_transitions

    @staticmethod
    def get_transactions_by_client(params: dict) -> object:
        """
            Args:
                params (dict): Example
                    ::
                        {
                        'params' (dict): {
                           date_from: AAAA-MM OR AAAA-MM-DD,
                           date_to:  AAAA-MM OR AAAA-MM-DD,
                           exact_date:  AAAA-MM OR AAAA-MM-DD,
                           type_transactions: payments,
                           disbursement_numbers: 121,
                           disbursement_states: "init, completed",
                           perPage (int): Maximum records per page
                           pageNumber (int): page required,
                           contact_id: 1,
                           product_id: 1,
                           credit_line_uid: 1
                        }
                    }
            Returns:
                Dict with response or error
        """
        # GE params -----------------------------------------------------
        per_page = int(params.get("perPage", 10))
        page_number = int(params.get("pageNumber", 1))
        date_from = params.get("date_from", None)
        date_to = params.get("date_to", None)
        exact_date = params.get("exact_date", None)
        get_active_disbursement = params.get("get_active_disbursement", None)

        reversed_order = False
        order_by = params.get("orderBy", "date")
        if "-" in order_by:
            reversed_order = True
            order_by = order_by.split("-")[1]

        # Filters transactions
        type_transactions = params.get("type_transactions", "").split(",")
        disbursement_state = params.get(
            "disbursement_state", [])
        disbursement_number = params.get(
            "disbursement_number", [])

        if disbursement_state:
            disbursement_state = disbursement_state.replace(" ", "").split(",")

        contact_id = params.get("contact_id", None)
        product_uuid = params.get("product_uuid", None)
        credit_line_uid = params.get("credit_line_uid", None)
        # -----------------------------------------------------------------
        if not contact_id:
            raise ContactNotFound(contact_id)

        query_disbursements = {}
        contact, _, _ = get_base_records(
            {
                'contactId': params.get("contactId", contact_id)
            }
        )
        query_disbursements["contact_id"] = contact.get("id")

        if product_uuid:
            query_disbursements["product_id"] = product_uuid

        if credit_line_uid:
            credit_line = CreditLinesQuerySet.get_by_line({
                'uid': credit_line_uid,
                "is_active": True,
                'deleted_at': None
            })

            if not credit_line:
                raise CreditLineNotFound
            query_disbursements["credit_line_id"] = str(credit_line.id)

        if not query_disbursements and not disbursement_number:
            raise QueryRequiredParams

        if exact_date and (date_from or date_to):
            raise DateCombinationError

        if not exact_date and (not date_from or not date_to
                               ) and not query_disbursements:
            raise RangeNeeded

        if not disbursement_number:
            query_disbursements[
                "flow_state__in"
            ] = disbursement_state if disbursement_state else [
                DisbursementStatus.DISBURSED.value,
                DisbursementStatus.PAID.value
            ]

        day_from = "01"

        if not exact_date:
            if date_to:
                day_to = last_day_month(date_to)
            else:
                day_to = last_day_month()
        else:
            day_to = last_day_month(exact_date)

        payment_date_at = []

        if exact_date and not disbursement_number:
            validate_format_date(exact_date)
            query_disbursements[
                "plan_start_date__gte"] = add_last_day(exact_date, day_from)
            query_disbursements[
                "plan_start_date__lte"] = add_last_day(exact_date, day_to)

            payment_date_at.append(add_last_day(exact_date, day_from))
            payment_date_at.append(add_last_day(exact_date, day_to))

        elif date_from and date_to and not disbursement_number:
            validate_format_date(date_from)
            validate_format_date(date_to)

            query_disbursements[
                "plan_start_date__gte"] = add_last_day(date_from, day_from)
            date_end = "{} {}".format(add_last_day(
                date_to, day_to), "23:59:59")
            query_disbursements[
                "plan_start_date__lte"] = date_end

            payment_date_at.append(add_last_day(date_from, day_from))
            payment_date_at.append(add_last_day(date_to, day_to))

        if disbursement_number:
            query_disbursements.pop("contact_id", {})
            query_disbursements.pop("product_id", {})
            query_disbursements.pop("credit_line_id", {})
            query_disbursements.pop("plan_start_date__lte", {})
            query_disbursements.pop("plan_start_date__gte", {})

            query_disbursements["uid"] = disbursement_number
            payment_date_at = []

        if get_active_disbursement:
            query_disbursements.pop("plan_start_date__lte", {})
            query_disbursements.pop("plan_start_date__gte", {})

        disbursements_items_to_keep = [
            "id",
            "uid",
            "meta_info",
            "plan_start_date",
            "meta_info",
            "principal",
            "periods",
            "contact_bank",
            "days_late",
            "flow_state"
        ]

        type_payment = "payment"
        type_disbursement = "disbursement"

        disbursements = [format_mongo_object(
            disbursemet,
            items_to_keep=disbursements_items_to_keep) for disbursemet in
            DisbursementQuerySet.find_all(query_disbursements)]

        # 3 - Build response --------------------------------------------------
        query = {
            "contact_id": contact.get("id")
        }
        if disbursement_number:
            query["id__in"] = [
                ObjectId(disbursement["id"]) for disbursement in disbursements]

        all_disbursements = DisbursementQuerySet.find_all(query)

        params_payments = {
            "params": {
                "perPage": 100,
                "paid_at": payment_date_at,
            }
        }
        if disbursement_number:
            params_payments["params"].pop("paid_at", {})

        params_payments["disbursements_ids"] = [str(
            disbursement["id"]) for disbursement in all_disbursements]

        payments_items_to_keep = [
            "uuid",
            "date_at",
            "orignal_amount",
            "disbursement_id",
            "capital",
            "debt_left",
            "total_charges",
            "meta_calculate",
            "meta_charges",
            "payment_request_id",
            "original_amount"
        ]

        info_payments = []
        if type_payment in type_transactions:
            info_payments = [format_mongo_object(
                payment,
                items_to_keep=payments_items_to_keep) for payment in
                PaymentsQuerySet.find_payments_by_disbursements_ids(
                    params_payments).get("payments", [])]

        # 4 - Clean data -----------------------------------------
        key_to_add_and_rename = "date"
        list_disbursment = rename_and_add_key_in_list_of_dict(
            items=(disbursements if type_disbursement
                   in type_transactions or disbursement_number else []),
            old_key="plan_start_date",
            new_key=key_to_add_and_rename,
            add_new_key={"type": type_disbursement}
        )
        list_payments = rename_and_add_key_in_list_of_dict(
            items=info_payments,
            old_key="date_at",
            new_key=key_to_add_and_rename,
            add_new_key={"type": type_payment}
        )

        transactions = Paginator(
            object_list=list_disbursment + list_payments,
            per_page=per_page,
            order_by=order_by,
            reversed_order=reversed_order
        )

        transactions_history = {}
        for transaction in transactions.get_page(page_number):
            data_split = transaction[key_to_add_and_rename].split("-")
            date_format = GENERAL_STRING_FORMATTING.format(
                data_split[0],
                data_split[1]
            )
            # Update/Add info payments/disbursements
            if transaction.get("type", None) == type_disbursement:
                transaction.update(
                    DisbursementHandler.extra_data_disbursement(
                        transaction
                    )
                )

            if transaction.get("type", None) == type_payment:
                actual_info_disbursement = DisbursementQuerySet.find({
                    "id": ObjectId(transaction["disbursement_id"])
                })
                transaction.update(
                    DisbursementHandler.extra_data_payment(
                        transaction,
                        actual_info_disbursement
                    )
                )

            # Data grouping by date
            if date_format in transactions_history:
                transactions_history[
                    date_format].append(transaction)
            else:
                transactions_history[date_format] = []
                transactions_history[date_format].append(transaction)

        return {
            "transactions": transactions_history if transactions_history else [],
            "records": transactions.count(),
            "total_pages": transactions.num_pages(),
            "per_page": per_page,
            "page": page_number,
        }

    @staticmethod
    def extra_data_disbursement(disbursement: dict) -> dict:
        extra_data = {}
        extra_data["destination_account"] = disbursement.pop(
            "contact_bank", {}).get(
                "destination_account_num", "")

        if not extra_data["destination_account"]:
            extra_data["destination_account"] = disbursement.get(
                "meta_info", {}).get(
                    "store", "")
        return extra_data

    @staticmethod
    def extra_data_payment(payment: dict, disbusement: object) -> dict:
        extra_data = {}

        debt_left = payment.pop("debt_left", {})
        debt_left = debt_left if debt_left not in ["None", None] else {}
        if debt_left:
            debt_left = json.loads(debt_left)

        periods = disbusement.periods
        last_quota = 0

        quotas_paid = debt_left.get("quotas_paid", [])
        if quotas_paid:
            last_quota = sorted(
                quotas_paid,
                key=itemgetter(
                    'quota_number'))[-1].get(
                "quota_number")

        # Info payment
        method = {}
        pay_req = PaymentRequestSqlQuerySet.find(
            {"id": payment.pop("payment_request_id")})
        if pay_req.get("payment_method_id", None):
            method = PaymentMethodsSqlQuerySet.find(
                {"id": pay_req["payment_method_id"]})
        meta_charges = PaymentsQuerySet.get_meta(payment['meta_charges'])
        # Info charges
        charges_default = {"fng": 0, "seguro": 0, "interes": 0, "iva": 0}
        others_charges = {}

        # Data response
        extra_data["date"] = payment.get("date", "")
        extra_data["capital"] = float(payment.pop("original_amount", None))
        extra_data["disbursement_id"] = disbusement.uid
        extra_data["origin_payment"] = method.get("name", "").replace("-", " ")
        extra_data["quotas"] = f"{last_quota}/{periods}"
        extra_data["payment_capital"] = float(payment.pop("capital", 0))
        extra_data["payment_charges"] = float(payment.pop("total_charges", 0))
        extra_data["charges"] = DisbursementHandler.format_charges(
            meta_charges
        )
        extra_data["balance"] = float(
            debt_left.get("today_to_pay", {}).get("total", 0))

        for charge, values in debt_left.get("readable_charges", {}).items():
            if charge in charges_default:
                charges_default[charge] = values["total"]
            else:
                others_charges[charge] = values["total"]

        extra_data.update(charges_default)
        extra_data["ea_iva"] = extra_data.pop("interes")
        extra_data["others_charges"] = others_charges

        return extra_data

    @staticmethod
    def format_charges(meta_charges: str) -> dict:
        response = {}
        if not meta_charges:
            return response

        inf_meta_charges = utils.bytes_to_json(meta_charges)
        for charge in inf_meta_charges:
            val = 0
            taxes = charge.get("taxes", [])
            if taxes and isinstance(taxes, list):
                val = taxes[0].get("val", 0)

            response[charge["name"]] = {
                "base": charge.get("base", 0),
                "val": val,
                "total":  charge.get("total", 0)
            }
        return response

    @staticmethod
    def repair(request):
        service_location = settings.DISBURSEMENTS_COMPONENTS.format(
            "create_quotas")
        module = importlib.import_module(service_location)

        query = {
            "flow_state": DisbursementStatus.DISBURSED.value
        }

        disbursements = DisbursementQuerySet.find_all(query)
        disbursements_to_edit = []

        for disbursement in disbursements:
            plan_start_date = disbursement.plan_start_date
            quotas = disbursement.quotas
            if disbursement.request_date != plan_start_date:
                disbursements_to_edit.append({
                    "plan_start_date": str(plan_start_date),
                    "new_plan_start_date": str(disbursement.request_date),
                    "uid": disbursement.uid
                })

                apply = request.get("apply", None)
                if apply:
                    disbursement_updated = DisbursementQuerySet.\
                        update({"uid": disbursement.uid},
                               {
                            "quotas": [],
                            "flow_state_reason": "repair plan_start_date"
                        })
                    product = ProductsQuerySet.find({
                        "uuid": disbursement.product_id
                    })
                    try:
                        getattr(module, 'Service').run(
                            disbursement=format_mongo_object(
                                disbursement_updated),
                            data={},
                            product=product,
                            params={}
                        )
                    except Exception as error:
                        info = f"Error repair {error}"
                        DisbursementQuerySet.\
                            update({"uid": disbursement.uid},
                                   {
                                "quotas": quotas,
                                "plan_start_date": plan_start_date,
                                "flow_state_reason": "Reestore plan_start_date"
                            })
                        logger.error(str(info))

        return disbursements_to_edit

    @staticmethod
    def all_disbursements(params: dict) -> dict:
        disbursed_query = {}

        if params.get('contact_id', None):
            query_contact = {'contactId': params['contact_id']}
            contact_info, _, _ = get_base_records(query_contact)
            disbursed_query['contact_id'] = str(contact_info["id"])

        if params.get('credit_line', None):
            credit_line = CreditLinesQuerySet.find(
                {'uid': params['credit_line']})
            if not credit_line:
                raise CreditLineNotFound
            disbursed_query['credit_line_id'] = str(credit_line.id)

        if params.get('credit_request', None):
            credit_line = CreditLinesQuerySet.find(
                {'credit_request_id': params['credit_request']})
            if not credit_line:
                raise CreditRequestNotFound
            disbursed_query['credit_line_id'] = str(credit_line.id)

        if params.get('states', None):
            array_states = (json.loads(params['states'])
                            if isinstance(params['states'], str) else params['states'])
            disbursed_query['flow_state__in'] = array_states

        info_disbursements = DisbursementQuerySet.find_and_return_paginator(
            params,
            disbursed_query
        )

        list_disbursement = []
        if info_disbursements.get('disbursements', {}):
            for disbursement in info_disbursements['disbursements']:
                info_contact = ContactsModelQuerySet.find(
                    {"id": disbursement.contact_id})
                info_contact.pop("id")
                credit_line = CreditLinesQuerySet.find(
                    {'id': disbursement.credit_line_id})

                list_disbursement.append({
                    "plan_start_date": str(disbursement.plan_start_date),
                    "principal": str(disbursement.principal),
                    "periods": disbursement.periods,
                    "credit_request_id": credit_line.credit_request_id,
                    "contact": info_contact,
                })
            info_disbursements["disbursements"] = list_disbursement
        return info_disbursements

    @staticmethod
    def get_all_info(params: dict) -> dict:
        contact_id = params.get('contact_id')
        credit_line_uid = params.get('credit_line_uid')

        if not credit_line_uid and not contact_id:
            raise DataRequredContactOrCredit

        contact = None
        if contact_id:
            contact, _, _ = get_base_records({
                'contactId': contact_id
            })
            if not contact:
                raise ContactNotFound(contact_id)

        query = {
        }
        response = {}
        if contact:
            query["contact_id"] = contact['id']

        if credit_line_uid:
            query["uid"] = credit_line_uid

        credit_lines = CreditLinesQuerySet.find_all(query)

        for credit_line in credit_lines:
            credit_line_data = {}
            credit_line_data = format_mongo_object(credit_line)
            credit_line_data["disbursements"] = []

            disbursements = DisbursementQuerySet.find_all({
                'credit_line_id': str(credit_line.id)
            })

            for disbursement in disbursements:
                disbursement = format_mongo_object(disbursement)

                payments = PaymentsQuerySet.find_all({
                    'disbursement_id': str(disbursement.get("id")),
                })
                disbursement["payments"] = []
                for payment in payments:
                    disbursement["payments"].append(
                        format_mongo_object(payment))

                credit_line_data["disbursements"].append(disbursement)
            response.update({credit_line_data["uid"]: credit_line_data})

        return response

    @staticmethod
    def disbursement_calculator_object(params: dict) -> tuple:
        """_summary_

        Args:
            params (dict): {
                date: "AAAA-MM-DD",
                "disbursement:"1192328123"
                }

        Returns:
            dict: _description_
        """

        disbursement = DisbursementQuerySet.find({
            "uid": params.get("disbursement", None)
        })
        if not disbursement:
            raise DisbursementNotFound

        calculations_config = {
            "calculation_steps": []
        }
        contact, product, _ = get_base_records({
            'productId': disbursement.product_id,
            'contactId': disbursement.contact_id
        })

        disbursement = format_mongo_object(disbursement)
        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement,
            raise_error=False,
            specific_date=params.get("date", None)
        )
        _ = calculate_instance.process()
        if not calculate_instance.result:
            return falcon.HTTP_400, {
                "error": calculate_instance.error_ms_calculator,
                "data_sent": calculate_instance.calculator_object
            }

        return falcon.HTTP_200, {
            "response": calculate_instance.result,
            "data_sent": calculate_instance.calculator_object
        }

    @staticmethod
    def disbursement_detail(disbursement_uid: str, date: str) -> tuple:
        """_summary_

        Args:
            params (dict): {
                date: "AAAA-MM-DD",
                "disbursement:"13"
                }

        Returns:
            dict: {}
        """
        disbursement = DisbursementQuerySet.find({
            "uid": disbursement_uid
        })
        if not disbursement:
            raise DisbursementNotFound

        params = {
            'contactId': disbursement.contact_id,
            'productId': disbursement.product_id,
            'validate_credit_line': False,
            'params': {
                'debtDate': date,
                'states': [DisbursementStatus.PAID.value,
                           DisbursementStatus.DISBURSED.value
                           ],
                'idDisbursement': disbursement_uid,
                'checkStatesInCal': True
            }
        }

        return DisbursementHandler.get_disbursement(params)

    @staticmethod
    def sum_value_disbursements(key: str, query: dict):
        """_summary_

        Args:
            key (str): (principal) - key to sum for disbursements
            query (dict): query disbursement

        Returns:
            float: sum for key
        """
        disbursements = DisbursementQuerySet.find_all(query)
        return float(sum(diccionario[key] for diccionario in disbursements))

    @staticmethod
    def update_disbursments_quotas(payment_plan: dict) -> None:
        """_summary_

        Args:
            new_quotas (dict): _description_
        """
        for _, payment_plan in payment_plan.items():

            if not payment_plan.get('new_payment_plan'):
                continue

            disbursement_uid = payment_plan.get("disbursement_uid", None)
            new_quotas = payment_plan.get("new_payment_plan", None)

            disbursement = DisbursementQuerySet.find({"uid": disbursement_uid})
            if not disbursement:
                raise DisbursementNotFound

            final_cuotas = []
            for index_old_quota, old_quota in enumerate(disbursement.quotas):
                # Quota paid
                if "updated_at" in old_quota:
                    final_cuotas.append(old_quota)

                # Quota delete
                elif (
                    new_quotas[index_old_quota].get(
                        "total_quota_value") == 0 and new_quotas[
                        index_old_quota].get("paid", None)):
                    break
                # New Quota refinanced
                else:
                    quota = new_quotas[index_old_quota]
                    number = int(quota["quota"])
                    quota_before_date = new_quotas[number - 1]['payment_date']
                    init_date = str(parse_date(quota_before_date,
                                               no_time=True
                                               ) + datetime.timedelta(days=1))
                    single_quota = format_quotas_calculator(
                        quota, number, init_date
                    )
                    single_quota["is_late"] = old_quota["is_late"]
                    final_cuotas.append(single_quota)

            DisbursementQuerySet.update(
                {"uid": disbursement_uid},
                {"quotas": final_cuotas}
            )
