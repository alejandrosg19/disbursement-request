import json
from os import environ
from config import logger
from app.core.common.utils import format_mongo_object
from app.core.common.helpers import get_base_records

from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    CreditLinesQuerySet
)
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.infraestructure.queryset import TemplateQuerySet
from app.core.disbursement_request.map_dict import update_data_map


class Service:
    @staticmethod
    def run(**kwargs):
        """[summary]

        Returns:
            [params]: ['email successful_purchase'...]
            params are loaded ONLY when executed from a transition
        """
        disbursement = kwargs.get('disbursement', {})
        emails_to_send = kwargs.get('params', [])
        disbursement_context = (disbursement if isinstance(
            disbursement, dict) else format_mongo_object(disbursement))

        if not disbursement_context:
            return
        contact, product, _ = get_base_records({
            'productId': disbursement_context.get("product_id", {}),
            'contactId': disbursement_context.get("contact_id", {})
        })
        credit_line = CreditLinesQuerySet.find({
            "id": disbursement_context["credit_line_id"]
        })
        credit_request = CreditRequestQuerySet.find({
            "code": credit_line["credit_request_id"]
        })
        context = {
            "product": format_mongo_object(product),
            "disbursement": disbursement_context,
            "credit_request": format_mongo_object(credit_request),
            "credit_line": format_mongo_object(credit_line),
            "contact": format_mongo_object(contact)
        }
        for email in emails_to_send:
            data_to_map = TemplateQuerySet.find({"name": email})
            if not data_to_map:
                logger.error(f"Email name {email} not found")
                continue

            response = update_data_map(
                data_to_map["data"],
                data_to_map["data"]["vars_to_map"],
                context)

            response.pop("vars_to_map")
            try:
                source = environ.get(
                    'SOURCE_SEND_EMAIL',
                    'comunications.aliatu.email.templates'
                )
                data_to_send = json.dumps(response)
                EventBridgeServiceProvider.put_events(
                    source=source,
                    detail_type='Notification',
                    detail=data_to_send
                )
                data_to_log = "send email type: {} client: {} Data: {}".format(
                    response.get('slug', ''),
                    email,
                    data_to_send
                )
                logger.info(data_to_log)
            except Exception as e:
                error = 'Error when notifying email {} \ndata send: {}'.format(
                    e, data_to_send)
                logger.error(error)
        return disbursement
