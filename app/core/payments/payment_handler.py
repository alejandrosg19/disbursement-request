import bson
import uuid
import importlib
from config import logger
from config import redis, settings, Session
from app.core.common.models.mysql import PaymentRequest
from app.core.common.utils import get_now, parse_date, meta_date, as_dict
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    DisbursementQuerySet,
    PaymentMethodsSqlQuerySet,
    PaymentRequestSqlQuerySet
)
from app.core.payments.exceptions import (
    ExtraInformationValidation,
    InvalidSignature,
    PaymentMethodNotFound,
    PaymentNotApproved,
    PaymentRequestProcessDuplication,
    PaymentRequestReferenceNotFound,
    PreviousPaymentRequestsExist
)
from app.core.common.enums import DisbursementStatus


class PaymentHandler:
    REDIS_PAY_REQ_KEY = 'payment_request_signature'

    @staticmethod
    def run(data):
        if 'provider_id' not in data:
            return

        query = {
            'uuid': data['provider_id'],
            'deleted_at': None
        }
        payment_method_model = PaymentMethodsSqlQuerySet.find(query)
        if not payment_method_model:
            raise PaymentMethodNotFound

        payment_driver = PaymentHandler \
            .get_driver(payment_method_model['name'])
        payment_driver = payment_driver(data, payment_method_model['id'])
        PaymentHandler.driver_validation(payment_driver)

        payment_processed = data.get('payment_processed', False)
        payment_request = PaymentHandler.store_payment_request(
            payment_driver, payment_processed)
        return payment_driver, payment_request

    @staticmethod
    def get_driver(driver_name):
        driver_name = driver_name.replace(" ", "").replace("-", "")
        service_location = settings.PAYMENT_DRIVER_LOCATION
        module = importlib.import_module(service_location)
        return getattr(module, driver_name)

    @staticmethod
    def driver_validation(payment_driver):
        if not payment_driver.valid_signature():
            raise InvalidSignature

        if not payment_driver.transaction_approved():
            raise PaymentNotApproved
        try:
            payment_driver.extra_info_validation()
        except Exception as error:
            raise ExtraInformationValidation(error)

        payment_data_signature = payment_driver.get_data_signature()
        signature_key = (
            f"{PaymentHandler.REDIS_PAY_REQ_KEY}_{payment_data_signature}")
        cache_key = redis.get(signature_key)
        if cache_key:
            raise PaymentRequestProcessDuplication
        else:
            redis.set(
                signature_key,
                payment_data_signature,
                ex=86400
            )

    @staticmethod
    def store_payment_request(payment_driver, payment_processed=False):
        payment_reference = payment_driver.get_reference()
        disbursement_id = None
        credit_line_id = None
        contact_id = None
        if bson.objectid.ObjectId.is_valid(payment_reference):
            disbursement = DisbursementQuerySet.find({'id': payment_reference})
            disbursement_id = str(disbursement['id'])
            credit_line_id = str(disbursement['credit_line_id'])
            contact_id = disbursement['contact_id']
        else:
            disbursement = (DisbursementQuerySet.
                            find({'uid': payment_reference}))
            if disbursement:
                disbursement_id = str(disbursement['id'])
                credit_line_id = disbursement['credit_line_id']
                contact_id = disbursement['contact_id']
            else:
                credit_line = (CreditLinesQuerySet.
                               find({'uid': payment_reference}))
                if not credit_line:
                    raise PaymentRequestReferenceNotFound
                credit_line_id = credit_line['id']
                contact_id = credit_line['contact_id']

        if len(payment_driver.get_date().split(" ")) > 1:
            date = meta_date(parse_date(payment_driver.get_date()), '%Y-%m-%d')
        else:
            date = payment_driver.get_date()

        error, error_information = (
            PaymentHandler.validate_previous_payments(
                date, credit_line_id, disbursement_id)
        )

        if error:
            error = "{} \n error information: {}".format(
                error,
                error_information
            )
            logger.error(error)
            raise PreviousPaymentRequestsExist

        data = {
            'uuid': str(uuid.uuid4()),
            'reference': payment_driver.get_payment_reference(),
            'date_to_calculate': date,
            'amount': payment_driver.get_amount(),
            'sign': payment_driver.get_data_signature(),
            'payment_method_id': payment_driver.get_payment_method_id(),
            'is_debit': payment_driver.is_debit(),
            'user_id': payment_driver.get_who_send_payment(),
            'disbursement_id': str(
                disbursement_id) if disbursement_id else None,
            'credit_line_id': str(
                credit_line_id) if credit_line_id else None,
            'contact_id': contact_id,
            'amount_applied': 0,
            'meta_request': '/tmp',
            'meta_calculator': '/tmp',
            'created_at': get_now(),
            'updated_at': get_now()
        }

        if payment_processed:
            data["processed_at"] = get_now()

        record = PaymentRequestSqlQuerySet.save_record(data)
        PaymentRequestSqlQuerySet.save_meta(
            {'id': record['id']},
            'meta_request',
            payment_driver.get_full_message()
        )

        return record

    @staticmethod
    def validate_previous_payments(date, credit_line, disbursement_id=None):
        session_payment = Session()
        error = None
        error_information = None
        date_payment_request = None

        query = {
            "credit_line_id": str(credit_line),
            "deleted_at": None
        }

        if disbursement_id:
            query['disbursement_id'] = disbursement_id

        last_payment_request = as_dict(
            session_payment.query(PaymentRequest)
            .filter_by(**query)
            .order_by(PaymentRequest.id.desc()).first()
        )

        if last_payment_request:
            date_payment_request = last_payment_request.get(
                'date_to_calculate', None)

        if (date_payment_request and date < date_payment_request):
            error = ("Error it is not possible to amortize a payment "
                     "with a date prior to an existing one")
            error_information = {
                "Payment date": date,
                "Date last payment": last_payment_request['date_to_calculate']
            }

        query_disbursements = {
            "credit_line_id": str(credit_line),
            "flow_state": DisbursementStatus.DISBURSED.value,
            "is_active": True
        }
        disbursements = DisbursementQuerySet.find_all(
            query_disbursements
        )
        if not disbursements:
            error = (
                "Unable to save payment request , no active disbursements found")
            error_information = {
                "Query": str(query_disbursements)
            }

        return (error, error_information)
