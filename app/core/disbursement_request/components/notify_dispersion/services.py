import json
from config import logger
from os import environ
from app.core.common.helpers import get_base_records
from app.core.common.utils import format_mongo_object
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    ProductsQuerySet,
    DisbursementQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        try:
            disbursement = format_mongo_object(kwargs['disbursement'])

            # Get disburement updated
            disbursement = format_mongo_object(DisbursementQuerySet.find({
                "id": disbursement["id"]}))
            contact, _, _ = get_base_records({
                "contactId": disbursement.get("contact_id")
            })
            credit_line = CreditLinesQuerySet.find(
                {"id": disbursement["credit_line_id"]})
            product = ProductsQuerySet.find({
                "uuid": disbursement.get("product_id")
            })

            body = {
                "uid": disbursement.get("uid"),
                "uuid": disbursement.get("uuid"),
                "created_at": disbursement.get("created_at", ""),
                "contact_document": contact.get("document", ""),
                "product_id": disbursement.get("product_id"),
                "flow_state": disbursement.get("flow_state"),
                "period_type": disbursement.get("period_type"),
                "periods": disbursement.get("periods"),
                "principal": disbursement.get("principal"),
                "original_principal": disbursement.get("original_principal"),
                "plan_finish_date": disbursement.get("plan_finish_date"),
                "plan_start_date": disbursement.get("plan_start_date"),
                "is_active": (1 if disbursement.get("is_active") else 0),
                "contact_bank": disbursement.get("contact_bank"),
                "credit_request_code": credit_line["credit_request_id"],
                "company": product["company"]["uuid"],
                "disperison": getattr(product, 'dispersion', None)
            }
            source = environ.get(
                "SOURCE_NOTIFICATIONS_DISPERSION_DISBURSEMENTS", None)

            if not source:
                return kwargs['disbursement']

            EventBridgeServiceProvider.put_events(
                source=source,
                detail_type='Notification',
                detail=json.dumps(body)
            )
            logger.info("Datos enviados a source: {}: {}".format(source, body))
            return kwargs['disbursement']

        except Exception as e:
            error = f"{e} notify"
            logger.error(str(error))
            return kwargs['disbursement']
