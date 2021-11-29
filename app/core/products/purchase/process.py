from bson import json_util
import ast
import json
from sqlalchemy.orm import query
from config import redis
from config.settings import REDIS_OTP_KEY
from bson.objectid import ObjectId
from app.core.common.helpers import get_base_records
from app.core.common.utils import (
    validate_full_date,
    dict_to_redis_format,
    bites_to_dict
)

from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    PaymentRequestSqlQuerySet,
    PaymentsQuerySet,
    DisbursementQuerySet,
    CreditLinesModel,
    ExternalProductsQuerySet
)

from app.core.common.exceptions import (
    CreditLineExist,
    InvalidFormatDate,
    PaymentRequestNotFound
)
from app.core.common.enums import (
    WaldosStatusResponse,
    WaldosStatusCodeResponse,
    WaldosOtpStatusCodeResponse,
    DisbursementStatus
)
from app.core.common.utils import (
    get_now,
    parse_date,
    add_or_substract_time,
    str_date
)
from app.core.payments.payment_handler import PaymentHandler


class PurchaseProcess:

    @staticmethod
    def get_info(contact_id: str) -> dict:
        """[summary]

        Args:
            contact_id: str
        Returns:
            dict: [disbursement]
        """

        contact, _, _ = get_base_records(
            {'contactId': contact_id})

        credit_line = CreditLinesModel.find({
            'contact_id': contact_id,
            'is_active': True
        })

        response = {
            'customer_name': contact['name'],
            'folio': credit_line.uuid if credit_line else None,
            # TODO validate status to return
            'purchase_id': "disbursement.uuid",
            'balance': (credit_line.amount_enabled if
                        credit_line else None),
            "status_code": WaldosStatusCodeResponse.APPROVED.value,
            'created_at': get_now()
        }
        return response

    @staticmethod
    def make_payment(data: dict) -> dict:
        """[summary]

        Args:
            data (dict): {
            'date': "%Y-%m-%d %H:%M:%S",
            'amount': 250000,
            'reference': "payment_renference",
            'is_debit': 'true',
            'provider_id': 1,
            'folio': '645724010', #credit_line (uid)
            'user': str: optional
        }
        Returns:
            dict: [description]
        """
        if not validate_full_date(data.get("date", None)):
            raise InvalidFormatDate

        PurchaseProcess.store_previus_data(
            data.get("reference", None)
        )

        _, payment = PaymentHandler.run(data)

    @staticmethod
    def make_reverse():
        pass

    @staticmethod
    def store_previus_data(payment_request_refence):
        payment_request = PaymentRequestSqlQuerySet.find({
            "reference": payment_request_refence
        })
        if not payment_request:
            raise PaymentRequestNotFound

        credit_line_id = payment_request.get("credit_line_id", None)
        query_credit_line = {
            "uid": credit_line_id
        }
        if ObjectId.is_valid(credit_line_id):
            query_credit_line = {"id": ObjectId(
                credit_line_id
            )}

        credit_line = CreditLinesQuerySet.find(query_credit_line)
        if not credit_line:
            raise CreditLineExist

        query_disbursements = {
            "credit_line_id": str(credit_line.id)
        }
        data_redis = {
            "credit_line": credit_line.to_json(),
            "disbursements": []
        }
        disbursements = DisbursementQuerySet.find_all(query_disbursements)

        for disbursement in disbursements:
            data_redis["disbursements"].append(disbursement.to_json())

        data_redis = dict_to_redis_format(data_redis)
        redis.set(1, data_redis)

    @staticmethod
    def reverse_previus_data(payment_request_refence):

        payment_request = PaymentRequestSqlQuerySet.find({
            "reference": payment_request_refence
        })

        if not payment_request:
            raise PaymentRequestNotFound
        payments = PaymentsQuerySet.find_all({
            "payment_request_id": payment_request_id
        })
