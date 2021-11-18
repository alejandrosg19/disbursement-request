from os import environ
import json
from app.core.common.utils import get_now
import uuid
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    PaymentsQuerySet,
    ContactQuerySet
)
from app.core.common.exceptions import (
    PaymentsNotFound,
    DisbursementNotFound,
    ContactNotFound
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
        # TODO carry out response process and send data to sns

        return data

    @staticmethod
    def notify_billing_payment(payment_request_id: str):
        payments = PaymentsQuerySet.find_all({
            "payment_request_id": payment_request_id
        })
        if not payments:
            raise PaymentsNotFound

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
            raise ContactNotFound

        data = {
            "rule_uuid": environ.get("BILLING_RULE_PAYMENTS",
                                     "00f3a1f1-192b-41ed-91c3-faada080cf3"),
            "product_uuid": disbursement.product_id,
            "applications": applications,
            "reference_uid": str(uuid.uuid4()),
            "reference_type": "BILLING PAYMENT",
            "date_at": get_now(),
            "contact": {
                "dni": contact["document"],
                "dni_type": "CC",
                "country": environ.get("BILLING_COUNTRY", None),
            }
        }
        topic = environ.get("BUS_BILLING_TOPIC_ARN", None)
        SNSServiceProvider.publish(
            topic, json.dumps(data), 'BILLING PAYMENT')
