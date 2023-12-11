import json
import ast
from os import environ
from app.core.disbursement_request.components.helpers import get_context_by_disbursement
from config import logger
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.infraestructure.queryset import TemplateQuerySet


class Service:
    @staticmethod
    def run(**kwargs):
        """[summary]

        Returns:
            [params]: ['email successful_disbursed'...]
            params are loaded ONLY when executed from a transition
        """
        source = environ.get('SOURCE_SEND_SLACK', None)
        disbursement = kwargs.get('disbursement', {})

        if not source:
            logger.error("slack source required")
            return disbursement

        context = get_context_by_disbursement(disbursement)
        slacks_to_send = kwargs.get('params', [])
        for slack in slacks_to_send:
            data_to_map = TemplateQuerySet.find({"name": slack})
            if not data_to_map:
                logger.error(f"slack templete {slack} not found")
                continue
            data_to_map = data_to_map["data"]
            credit_request = context["credit_request"].get("code", "-")
            data_to_map_str = str(data_to_map)
            data_to_map_str = data_to_map_str.replace(
                "{credit_request}", credit_request)
            data_to_map = ast.literal_eval(data_to_map_str)
            try:
                data_to_send = json.dumps(data_to_map)
                EventBridgeServiceProvider.put_events(
                    source=source,
                    detail_type='Notification',
                    detail=data_to_send
                )
                data_to_log = "sent slack Data: {}".format(
                    data_to_send
                )
                logger.info(data_to_log)
            except Exception as e:
                error = 'Error when notifying slack {} \ndata send: {}'.format(
                    e, data_to_send)
                logger.error(error)
        return disbursement
