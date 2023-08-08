import json
from config import redis
from config import settings
from bson.objectid import ObjectId
from concurrent.futures import wait
from concurrent.futures import ThreadPoolExecutor
from app.core.payments.payment_handler import PaymentHandler
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.helpers import get_base_records
from config.settings import (
    REDIS_TIME_OUT_REVERSE,
)
from app.core.common.utils import (
    validate_full_date,
    dict_to_redis_format,
    bytes_to_dict,
    get_now,
    current_milli_time
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    PaymentRequestSqlQuerySet,
    PaymentsQuerySet,
    PaymentsReturnQuerySet,
    DisbursementQuerySet,
    CreditLinesModel,
    ProductsQuerySet
)
from app.core.common.calculate_process import (
    CalculateProcess
)
from app.core.common.exceptions import (
    ContactNotFound,
    CreditLineNotFound,
    InvalidFormatDate,
    PaymentRequestNotFound,
    PaymentNotProcessedForInactiveDisbursements
)
from app.core.common.enums import (
    PurchaseProcessStatusResponse,
    PurchaseProcessStatusCodeResponse,
    DisbursementStatus
)
from app.core.disbursement_request.components.handler import ComponentsHandler
from app.core.common.enums import NotificationType


REDIS_REVERSE_PAYMENT_REFERENCE = (
    "payment_reference_{}_date_stored_{}")

REDIS_FIND_REVERSE_PAYMENT_REFERENCE = (
    "payment_reference_{}_date_stored_"
)


class PurchaseProcess:

    @staticmethod
    def get_info(credit_line_uid: str, validate_redis: bool = True) -> dict:
        """[summary]

        Args:
            credit_line_uid: str
        Returns:
            dict
        """
        credit_line = CreditLinesModel.find({
            'uid': credit_line_uid,
            'is_active': True
        })

        if not credit_line:
            raise CreditLineNotFound

        contact, product, _ = get_base_records({
            'contactId': credit_line.contact_id,
            'productId': credit_line.product_id
        })

        if not contact:
            raise ContactNotFound(credit_line.contact_id)

        name_process = DisbursementHandler.build_key_process_credit_line(
            credit_line.id, {'states': json.dumps([DisbursementStatus.DISBURSED.value])})

        key_process_redis = "{}{}".format(
            "purchase_process_",
            name_process
        )

        disbursement_storage = (
            DisbursementHandler.validate_disbursement_in_redis(key_process_redis))

        if disbursement_storage and validate_redis:
            return disbursement_storage

        disbursements = DisbursementQuerySet.find_all({
            'credit_line_id': str(credit_line.id),
            'flow_state': DisbursementStatus.DISBURSED.value,
            'is_active': True
        })

        calculations_config = ProductsQuerySet.get_calculation_config(product)

        futures = []
        info_futures = {}
        with ThreadPoolExecutor(max_workers=settings.NUMBER_THREADS_FOR_MULTITASKING) as executor:
            for app in disbursements:
                calculate_instance = CalculateProcess(
                    contact=contact,
                    product=product,
                    calculations_config=calculations_config,
                    disbursement=app,
                    specific_date=get_now(True)
                )

                future = executor.submit(calculate_instance.process)
                futures.append(future)
                info_futures.update({app.uuid: future})
            wait(futures)

        data_disbursements, resume = PurchaseProcess.create_data_disbursements(
            info_futures,
            disbursements
        )

        response = {
            'customer_name': contact.get("name", None),
            'credit_reference': credit_line.uid if credit_line else None,
            'balance': (credit_line.amount_enabled if
                        credit_line else None),
            "disbursements": data_disbursements,
            "resume": resume,
            'created_at': (str(credit_line.created_at) if
                           credit_line else None),
            "status": PurchaseProcessStatusResponse.APPROVED.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
        }
        DisbursementHandler.save_data_in_redis(
            response, key_process_redis)
        return response

    @staticmethod
    def create_data_disbursements(info_futures: dict, disbursements: list):
        data_disbursements = []
        itemized_charges = {}
        resume = {
            'last_quota': 0,
            'total': 0,
            'value': 0,
        }

        for app in disbursements:
            single_application = {}

            if info_futures.get(app.uuid, None):
                calculate_instance = info_futures[
                    app.uuid].result()

            today_to_pay = calculate_instance.to_pay_at_date()
            charges = calculate_instance.accumulated(formatted=True)
            today_to_pay["charges"] = charges

            last_quotas = []
            for quota in app.quotas:
                if quota['is_late'] == 1:
                    last_quotas.append(quota)

            single_application[app['uid']] = {
                'arrears': last_quotas,
                'todayToPay': today_to_pay
            }

            resume['total'] += (0 if 'total'not in today_to_pay
                                else today_to_pay['total'])
            resume['value'] += (0 if 'value' not in today_to_pay
                                else today_to_pay['value'])
            resume['last_quota'] += (0 if 'last_quota' not in today_to_pay
                                     else today_to_pay['last_quota'])

            itemized_charges = DisbursementHandler.sum_of_charges_itemized(
                charges, itemized_charges)

            data_disbursements.append(single_application)

        resume['meta'] = itemized_charges

        return data_disbursements, resume

    @staticmethod
    def make_payment(data: dict) -> dict:
        """[summary]

        Args:
            data (dict): {
            'date': "%Y-%m-%d %H:%M:%S",
            'amount': 250000,
            'reference': "payment_renference",
            'provider_id': 1,
            'credit_reference': '645724010', #credit_line (uid)
        }
        Returns:
            dict: [description]
        """
        if not validate_full_date(data.get("date", None)):
            raise InvalidFormatDate

        credit_line, disbursements = PurchaseProcess.get_previous_data(
            data.get("credit_reference", None)
        )

        disbursement_id = data.get('disbursement_id', None)
        data['is_debit'] = data.get('is_debit', "false")
        if disbursement_id:
            data["credit_reference"] = disbursement_id

        _, payment = PaymentHandler.run(data)

        reference = data.get("reference", None)

        PurchaseProcess.store_previous_data(
            credit_line,
            disbursements,
            reference
        )

        contact, _, _ = get_base_records(
            {'contactId': payment["contact_id"]})

        credit_line = CreditLinesModel.find({
            'id': payment["credit_line_id"],
            'is_active': True
        })
        # send Payment email
        ComponentsHandler(
            notification_types=[
                NotificationType.SUCCESSFULL_PAYMENT_CREDIT_LINE.value],
            extra_information={},
            credit_line=credit_line
        ).run()

        return {
            'customer_name': contact.get("name", None),
            'credit_reference': credit_line.uid if credit_line else None,
            'balance': (credit_line.amount_enabled if
                        credit_line else None),
            'created_at': (str(credit_line.created_at) if
                           credit_line else None),
            "status": PurchaseProcessStatusResponse.PROCESSING.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
        }

    @staticmethod
    def make_reverse(payment_request_refence):
        PurchaseProcess.reverse_previous_data_from_reference(
            payment_request_refence
        )
        return {
            "status": PurchaseProcessStatusResponse.REVERSED_PAYMENT.value,
            "status_code": PurchaseProcessStatusCodeResponse.APPROVED.value,
            'created_at': get_now()
        }

    @staticmethod
    def get_previous_data(credit_line_id):
        query_credit_line = {
            "uid": credit_line_id
        }
        if ObjectId.is_valid(credit_line_id):
            query_credit_line = {"id": ObjectId(
                credit_line_id
            )}

        credit_line = CreditLinesQuerySet.find(query_credit_line)
        if not credit_line:
            raise CreditLineNotFound

        query_disbursements = {
            "credit_line_id": str(credit_line.id),
            "flow_state": DisbursementStatus.DISBURSED.value,
            "is_active": True
        }
        disbursements = DisbursementQuerySet.find_all(
            query_disbursements
        )

        if not disbursements:
            raise PaymentNotProcessedForInactiveDisbursements

        return credit_line, disbursements

    @staticmethod
    def store_previous_data(credit_line: object,
                            disbursements: list,
                            reference: str):

        data_credit_to_redis = dict_to_redis_format(
            credit_line.to_json())

        key_redis = REDIS_REVERSE_PAYMENT_REFERENCE.format(
            reference,
            str(current_milli_time()))

        redis.set(
            key_redis,
            data_credit_to_redis,
            ex=int(REDIS_TIME_OUT_REVERSE)
        )

        for disbursement in disbursements:
            key_redis = REDIS_REVERSE_PAYMENT_REFERENCE.format(
                reference,
                str(current_milli_time()))

            data_disbursment_to_redis = dict_to_redis_format(
                disbursement.to_json())

            redis.set(
                key_redis,
                data_disbursment_to_redis,
                ex=int(REDIS_TIME_OUT_REVERSE)
            )

    @staticmethod
    def reverse_previous_data_from_reference(
            payment_request_refence):

        query_payment_request = {
            "reference": payment_request_refence,
            "deleted_at": None
        }
        payment_request = PaymentRequestSqlQuerySet.find(
            query_payment_request
        )

        key_to_find = REDIS_FIND_REVERSE_PAYMENT_REFERENCE.format(
            payment_request_refence
        )
        keys_to_maps = redis.keys(pattern='{}*'.format(key_to_find))

        disbursements_afected = payment_request.get(
            "application_amount", {})

        if not payment_request:
            _ = [redis.delete(key) for key in keys_to_maps]
            raise PaymentRequestNotFound

        if not disbursements_afected:
            _ = [redis.delete(key) for key in keys_to_maps]

        disbursements_afected_info = eval(
            disbursements_afected).keys(
        ) if disbursements_afected and \
            disbursements_afected != "None" else []

        keys_to_maps = redis.keys(pattern='{}*'.format(key_to_find))
        for key_found in keys_to_maps:
            data_bytes = redis.get(key_found)

            if data_bytes:
                data_to_json = bytes_to_dict(data_bytes)

                id_data_base = data_to_json.pop("_id", None)
                query = {"id": ObjectId(id_data_base)}

                credit_line = CreditLinesQuerySet.find(query)
                if credit_line:
                    CreditLinesQuerySet.update(query, data_to_json)

                disbursement = DisbursementQuerySet.find(query)

                if disbursement and str(
                        id_data_base) in disbursements_afected_info:
                    DisbursementQuerySet.update(query, data_to_json)

                redis.delete(key_found)

        # Update Mysql tables
        date = get_now()
        data_payment_request_to_update = {
            "deleted_at": date,
            "updated_at": date
        }
        PaymentRequestSqlQuerySet.update(
            query_payment_request,
            data_payment_request_to_update
        )
        query_set_payment = {
            "payment_request_id": payment_request["id"]
        }
        payments = PaymentsQuerySet.find_all(query_set_payment)
        for payment in payments:
            query_payment = {
                "id": payment["id"]
            }
            date = get_now()
            data_payment_to_update = {
                "deleted_at": date,
                "updated_at": date,
            }
            PaymentsQuerySet.update(
                query_payment,
                data_payment_to_update
            )

        payments_return = PaymentsReturnQuerySet.find_all(
            query_set_payment
        )
        for payment_return in payments_return:
            query_payment = {
                "id": payment_return["id"]
            }
            date = get_now()
            data_payment_to_update = {
                "deleted_at": date,
                "updated_at": date,
            }
            PaymentsReturnQuerySet.update(
                query_payment,
                data_payment_to_update
            )
