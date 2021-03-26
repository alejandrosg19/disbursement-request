import uuid
import json
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    DisbursementQuerySet,
    PaymentsQuerySet,
    PaymentRequestQuerySet,
    CreditLineSqlQuerySet,
    PaymentMethodsQuerySet,
)
from app.core.common.utils import get_now
from app.core.common.utils import parse_date
from app.core.common.calculate_process import CalculateProcess
from app.core.disbursement_request.transition_process import TransitionProcess
from app.core.common.helpers import get_base_records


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
