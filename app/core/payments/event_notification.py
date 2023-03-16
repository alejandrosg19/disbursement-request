import json
from os import environ
from app.core.common.utils import bytes_to_json
from functools import wraps
from config import logger

from app.core.common.helpers import get_base_records
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    PaymentsQuerySet,
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    ProductsQuerySet
)
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.calculate_process import (
    CalculateProcess
)


def handle_exceptions_notify(function):
    @wraps(function)
    def wrapper(*args, **kw):
        try:
            return function(*args, **kw)
        except Exception as e:
            logger.error(f"Error publicando pagos y/o mora: {e}")
    return wrapper


class EventNotification:

    @staticmethod
    @handle_exceptions_notify
    def notify_billing_quota_paid_or_arrears(disbursement: object,
                                             last_payments: dict = {},
                                             reference_type: object = None
                                             ) -> dict:

        notify = environ.get("FLAG_ACTIVE_NOTIFICATION_BILLING", True)
        if notify in ["0", 0, False, "False"]:
            logger.info("No se notifica a Billing")
            return

        source = environ.get("SOURCE_NOTIFICATION_BILLING", None)
        if not source:
            return {}

        updated_disbursement = DisbursementQuerySet \
            .find({'id': disbursement["id"]})

        if not updated_disbursement:
            return {}

        credit_line = CreditLinesQuerySet.find({
            "id": updated_disbursement.credit_line_id
        })
        credi_request = CreditRequestQuerySet.find({
            "code": credit_line.credit_request_id
        })
        _, product, _ = get_base_records({
            "productId": credit_line.product_id
        })

        data_to_publish = {
            "rule_uuid": environ.get("RULE_UUID_NOTIFICATION_BILLING", None),
            "product_uuid": credit_line.product_id,
            "reference_uuid": updated_disbursement.uuid,
            "reference_type": reference_type.value,
            "date_at": str(updated_disbursement.updated_at),
            "applications": [],
            "contact": {},
            "additional_information": {}
        }

        charges = {}
        quota_number = None
        if reference_type.name == "PAYMENT":
            if not last_payments:
                return {}
            data_to_publish["date_at"] = "{} 00:00:00".format(
                last_payments.get("date_at", ""))
            data_to_publish["reference_uuid"] = last_payments.get(
                "uuid", "")

            # GET charges from pay
            meta_chages = PaymentsQuerySet.get_meta(
                last_payments.get("meta_charges"))
            charges = bytes_to_json(meta_chages)
            capital = float(last_payments.get("capital", 0))
            charges.append({
                "code": "capital",
                "name": "capital",
                "quantity": 1,
                "unity_price": capital,
                "base": capital,
                "discount": 0,
                "neto": capital,
                "taxes": [],
                "total_taxes": 0,
                "total": capital
            })
            for charge in charges:
                charge["code"] = charge.get("code", "").upper()
                charge["name"] = "{} - APLICACI\u00f3N {}".format(
                    charge.get("name", "").upper(),
                    updated_disbursement.uid,
                )

        elif reference_type.name == "CREDIT_ARREARS":
            # GET charges from payment_date
            params = {
                "contactId": disbursement["contact_id"],
                "productId": disbursement["product_id"],
            }
            contact, product, _ = get_base_records(params)
            calculations_config = ProductsQuerySet.get_calculation_config(
                product)

            calculate_instance = CalculateProcess(
                contact=contact,
                product=product,
                calculations_config=calculations_config,
                disbursement=disbursement,
                specific_date=last_payments.get("payment_date", None))
            _ = calculate_instance.process()

            charges_detail = calculate_instance.payment_cascade(True)
            charges = charges_detail["charges_detail"]
            quota_number = last_payments.get("quota_number", None)

        data_app = {
            "id": disbursement.uuid,
            "charges": charges
        }
        if quota_number:
            data_app["quota"] = quota_number

        data_to_publish["applications"].append(data_app)
        # Contact info
        data_to_publish["contact"]["dni"] = credi_request.contact.get(
            "identifier")
        data_to_publish["contact"]["dni_type"] = ""
        data_to_publish["contact"]["country"] = ""

        # additional_information
        data_to_publish["additional_information"][
            "credit_request_uid"] = credit_line.credit_request_id

        data_to_publish["additional_information"][
            "disbursement_uid"
        ] = updated_disbursement.uid

        data_to_publish["additional_information"][
            "credit_line_slug"] = product.slug

        logger.info(f"Publicando data a source de pagos {source}")
        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=json.dumps(data_to_publish)
        )
        logger.info(f"notify_quota_paid: {data_to_publish}")
        return data_to_publish

    @staticmethod
    @handle_exceptions_notify
    def notify_billing_credit_note(
        disbursement: object,
        last_payments: dict = None,
        reference_type: object = None
    ):
        source = environ.get("SOURCE_NOTIFICATION_BILLING", None)
        if not source:
            return

        updated_disbursement = DisbursementQuerySet \
            .find({'id': disbursement.id})

        if not updated_disbursement:
            return

        credit_line = CreditLinesQuerySet.find({
            "id": updated_disbursement.credit_line_id
        })
        data_to_notify = {
            "rule_uuid": environ.get("RULE_UUID_NOTIFICATION_BILLING_CREDIT_NOTE",
                                     None),
            "product_uuid": credit_line.product_id,
            "reference_uuid": updated_disbursement.uuid,
            "reference_type": reference_type.value
        }
        if reference_type.name == "PAYMENT":
            if not last_payments:
                return
            data_to_notify["reference_uuid"] = last_payments.get("uuid")

        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=json.dumps(data_to_notify)
        )
        logger.info("credit_note: {}: {}".format(source, data_to_notify))
        return data_to_notify
