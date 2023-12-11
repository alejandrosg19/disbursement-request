import json
from os import environ
from app.core.disbursement_request.components.helpers import get_context_by_disbursement
from config import logger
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
        context = get_context_by_disbursement(disbursement)
        emails_to_send = kwargs.get('params', [])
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
