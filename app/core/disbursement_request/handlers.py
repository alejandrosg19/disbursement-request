import uuid
import json
import datetime

from constants_and_utils.utils.helpers import recursive_get
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    PaymentRequestQuerySet,
    CreditLineSqlQuerySet,
    PaymentMethodsQuerySet,
    ApplicationFreezesSqlQuerySet,
    CompaniesQuerySet,
)
from app.core.common.utils import (
    get_now,
    get_end_current_day,
    get_date_from_str,
    validate_date
)
from app.core.common.utils import parse_date
from app.core.common.exceptions import (
    DisbursementNotBelong,
    DataRequiredBank,
    ScopeNotFound,
    DataRequredPrepaid,
    CompanyNotFound,
    ProductNotFound,
)
from app.core.common.calculate_process import (
    CalculateProcess,
    CalculateExceptionDate,
    CreateOrUpdatePrepaidItem
)
from app.core.disbursement_request.transition_process import TransitionProcess
from app.core.common.helpers import get_base_records, validate_keys_in_dict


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
    def create_disbursement(params, data):
        contact, product, _ = get_base_records(params)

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

        #TODO update response when you have the product version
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
            raise DataRequiredBank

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

        contact, _, disbursement = get_base_records(params)
        if str(disbursement.contact_id) != str(params.get("contactId", {})):
            raise DisbursementNotBelong

        scope = data.get("scope", None)
        if not scope:
            raise ScopeNotFound

        list_keys = ["name", "value",
                     "description", "code",
                     "binded_to", "meta_info"]

        erros, info_prepaid = validate_keys_in_dict(data, list_keys, True)

        if erros:
            raise DataRequredPrepaid

        use_case_prepaid_item = CreateOrUpdatePrepaidItem()
        use_case_prepaid_item.run(
            disbursement,
            info_prepaid,
            scope
        )
        return {
            'message': "data saved successfully",
        }

    @staticmethod
    def get_companies_disbursements(request: dict) -> dict:
        """[Get disbursements, by companie_uuid-> product_id->disbursement]
        Args:
            request (dict): {
            'companie_uuid': companie_uuid,
            'params': dict of params: {
                "Perpage": 1,
                "page" 1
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
                        "principal": 1000000.0,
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
        list_uuid_products = ProductsQuerySet.find_product_by_companie(
            companie_uuid
        )
        # Info pagination
        params_paginator = request.get("params", {})
        query = {
            "product_id__in": list_uuid_products
        }

        info_disbursements = DisbursementQuerySet.find_and_return_paginator(
            params_paginator,
            query
        )
        disbursements = info_disbursements.get("disbursements", None)
        if not disbursements:
            return info_disbursements

        # Data return --------------------------------------------------------
        list_disbursement = []
        for disbursement in disbursements:

            product_id = disbursement.get("product_id", {})
            info_product = ProductsQuerySet.find({"uuid": product_id})

            list_disbursement.append({
                "id": disbursement.get("uuid"),
                "uid": disbursement.get("_id").get("$oid", ""),
                "contact_id": disbursement.get("contact_id"),
                "product_id": disbursement.get("product_id"),
                "flow_state": disbursement.get("flow_state"),
                "version": (info_product.version if info_product else None),
                "value": disbursement.get("value"),
                "period_type": disbursement.get("period_type"),
                "periods": disbursement.get("periods"),
                "principal": disbursement.get("principal"),
                "plan_finish_date": disbursement.get("plan_finish_date"),
                "plan_start_date": disbursement.get("plan_start_date"),
                "is_active": int(disbursement.get("is_active")),
                "contact_bank": disbursement.get("contact_bank", None),
                "contact_form": disbursement.get("contact_form", None),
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
                created_at[0] if len(created_at) > 0 and
                validate_date(created_at[0]) else None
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
            product_id = disbursement.get("product_id", "")
            product_info = ProductsQuerySet.find({"uuid": product_id})

            slug = ""
            if product_info:
                slug = product_info.slug

            info_disbursement = {
                "uid": disbursement.get("_id").get("$oid", ""),
                "state": disbursement.get("flow_state", ""),
                "plan_start_date": disbursement.get("plan_start_date", ""),
            }

            data_response[slug] = data_response.get(
                slug, []) + [info_disbursement]

        return {
            "data": data_response,
            "pagination": info_disbursements.get("pagination", ""),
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
            #TODO
            # calculatorVersion
            # calculatorVersion inputDataSetUp
            # RETURN  calculatorVersion
            return "calculatorVersion"

        return exception_date
