from os import environ
import json
from celery import shared_task
from app.core.common.utils import format_mongo_object
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.utils import as_dict
from sentry_sdk import (
    capture_message
)

NOTIFICACTION_TRANSACTION_CONFIG = {
    "DisbursementsModel": "11",  # TODO
    "ContactsModel": "22",  # TODO
    "CreditLinesModel": "33",  # TODO
    "CreditLinesModel": "33",  # TODO
    "Payments": "88",  # TODO
    "ReverseModel": "fdd"  # TODO
}


class NotifyTransaction:

    @staticmethod
    def notify(object_info: object):
        data = {}
        contract_name = ""

        # Mongo objects
        if "to_mongo" in dir(object_info):
            contract_name = object_info._class_name
            data = format_mongo_object(object_info)
            print(contract_name)

        # MySql objects
        elif "__class__" in dir(object_info):
            contract_name = str(object_info.__class__).split(
                ".")[-1].replace("'>", "")
            data = as_dict(object_info)

        if not data:
            return

        data["contract_uuid"] = NOTIFICACTION_TRANSACTION_CONFIG.get(
            contract_name, None)
        data["deleted_at"] = data.get("deleted_at", None)

        send_notify_transaction.delay(data)


@shared_task
def send_notify_transaction(data_to_send: dict):
    """_summary_

    Args:
        kwargs (dict): _description_
    """

    source = environ.get("SOURCE_NOTIFY_TRANSACTION", None)
    try:
        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=json.dumps(data_to_send)
        )
    except Exception as e:
        error = 'Error when notifying transaction {}'.format(
            e)
        capture_message(error)

    capture_message(
        f"transaction successfully sent: {data_to_send} to {source}")

    return f"The information was successfully sent to {source}"
