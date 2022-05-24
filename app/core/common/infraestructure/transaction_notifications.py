from os import environ
import json
import re
from celery import shared_task
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from sentry_sdk import (
    capture_message
)

NOTIFICACTION_TRANSACTION_CONFIG = {
    "DisbursementsModel": "222",
    "ContactsModel": "222",
    "CreditLinesModel": "222"
}


class NotifyTransaction:

    @ staticmethod
    def notify(object_info: object):
        if type(object_info) != dict:
            import pdb
            pdb.set_trace()
            # name = object_info._class_name  # class for mongo


@ shared_task
def send_notify_transaction(data_to_send: dict):
    """_summary_

    Args:
        kwargs (dict): _description_
    """

    source = environ.get(
        '....',
        '..')
    try:
        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=json.dumps(data_to_send)
        )
    except Exception as e:
        error = 'Error when notifying email {}'.format(
            e)
        capture_message(error)

    capture_message(
        f"transaction successfully sent: {data_to_send} to {source}")

    return f"The information was successfully sent to {source}"
