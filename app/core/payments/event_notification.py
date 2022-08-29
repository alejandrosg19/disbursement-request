from os import environ
import json
from config import logger
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.utils import get_now

from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    PaymentsQuerySet,
    ContactQuerySet,
    ProductsQuerySet,
    PaymentRequestSqlQuerySet,
)
from app.core.common.exceptions import (
    PaymentsNotFound,
    DisbursementNotFound,
    ContactNotFound,
    ProductNotFound,
    PaymentRequestNotFound
)
from app.core.common.infraestructure.sns_service_provider import SNSServiceProvider


class EventNotification:

    @staticmethod
    def notify_quota_paid(disbursement: object) -> dict:
        updated_disbursement = DisbursementQuerySet \
            .find({'id': disbursement.id})

        quotas = []
        for quota in updated_disbursement.quotas:
            if not quota['deleted_at'] and quota['is_late'] == 0:
                quotas.append(quota)

        if not quotas:
            return {
                "quotas": quotas
            }
        last_quota = quotas[-1]

        data = {
            'application': str(disbursement.id),
            'lastQuotaPaid': {
                'quotaNumber': last_quota['quota_number'],
                'lateTill': last_quota['late_till'],
                'startDate': last_quota['start_date'],
                'paymentDate': last_quota['payment_date']
            }
        }

        return data

    @staticmethod
    def notify_billing_payment(payment_request_id: str):

        payment_request = PaymentRequestSqlQuerySet.find({
            "id": payment_request_id
        }, True)

        if not payment_request:
            raise PaymentRequestNotFound

        payments = PaymentsQuerySet.find_all({
            "payment_request_id": payment_request_id
        })
        if not payments:
            raise PaymentsNotFound(payment_request_id)

        applications = []

        for payment in payments:
            applications.append({
                "id": payment["disbursement_id"],
                "charges": eval(
                    PaymentsQuerySet.get_meta(payment["meta_charges"]))
            })

        disbursement = DisbursementQuerySet \
            .find({'id': payments[0]["disbursement_id"]})

        if not disbursement:
            raise DisbursementNotFound

        contact = ContactQuerySet.find({"id": disbursement.contact_id})
        if not contact:
            raise ContactNotFound(disbursement.contact_id)

        product = ProductsQuerySet.find({"uuid": disbursement.product_id})
        if not product:
            raise ProductNotFound

        rule_uuid = None
        slug = None

        if "billing_rules" in dir(product):
            rule_uuid = recursive_get(
                product.billing_rules,
                'payment_process.rule_id',
                default=False
            )
            slug = recursive_get(
                product.billing_rules,
                'payment_process.slug',
                default=False
            )

        data = {
            "rule_uuid": rule_uuid,
            "product_uuid": disbursement.product_id,
            "applications": applications,
            "reference_uuid": payment_request.uuid,
            "reference_type": slug,
            "date_at": get_now(),
            "contact_dni": contact["document"]
        }

        topic = environ.get("SOURCE_NOTIFICATION_BILLING", None)

        if topic is None:
            return
        try:
            SNSServiceProvider.publish(
                topic, json.dumps(data), "payment")
        except Exception as e:
            logger.error("Error el enviar pago: {}".format(e))

        return "Success published"
