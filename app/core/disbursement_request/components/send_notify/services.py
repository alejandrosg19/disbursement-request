import json
from os import environ
from config import logger
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)


class Service:
    @staticmethod
    def run(data_to_send):

        source = environ.get('SOURCE_EVENT_BRIDGE_FIREBASE',
                             "comunications.waldos.firebase"),
        data_to_send = json.dumps(data_to_send)
        print(data_to_send)
        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=data_to_send
        )
        logger.info(f"Panel notify sent: {data_to_send}")
