import json
from os import environ
from config import settings, logger
from celery import shared_task
from functools import wraps
from app.core.common.utils import format_mongo_object
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.enums import DisbursementStatus
from app.core.common.utils import as_dict, ms_to_date


def handle_exceptions_notify(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            logger.error(e)
    return wrapper


class NotifyTransaction:

    @staticmethod
    @handle_exceptions_notify
    def notify(object_info: object):
        data = {}
        contract_name = None

        # Mongo objects
        if "to_mongo" in dir(object_info):
            contract_name = object_info._class_name
            data = format_mongo_object(object_info)

        # MySql objects
        elif "__class__" in dir(object_info):
            contract_name = str(object_info.__class__).split(
                ".")[-1].replace("'>", "")
            data = as_dict(object_info)

        if not data or not contract_name:
            return

        data["contract_id"] = settings.NOTIFICACTION_TRANSACTION_CONFIG.get(
            contract_name, None)
        data["deleted_at"] = data.get("deleted_at", None)
        if data["deleted_at"] in ["None", "Null", "none", "False", False]:
            data["deleted_at"] = None

        if not data["contract_id"]:
            return
        if contract_name == "CreditLinesModel":
            if not data.get("contact_id", None):
                return
            delete_at_credit_line = data.get(
                "deleted_at", {}).get("$date", None)
            if delete_at_credit_line:
                data["deleted_at"] = ms_to_date(delete_at_credit_line)

        if contract_name == "DisbursementsModel":
            if not data.get("contact_id", None) or not data.get(
                    "credit_line_id", None):
                return

            delete_at_disbursement = data.get(
                "deleted_at", {}).get("$date", None)

            if data.get("flow_state", None) not in [
                    DisbursementStatus.DISBURSED.value,
                    DisbursementStatus.PAID.value
            ] or not delete_at_disbursement:
                return
            if delete_at_disbursement:
                data["deleted_at"] = ms_to_date(delete_at_disbursement)

            for quota in data.get("quotas", []):
                quota["is_late"] = quota["is_late"] in ["1", 1, "True", "true"]

        send_notify_transaction.delay(data)


@shared_task
def send_notify_transaction(data_to_send: dict):
    """_summary_

    Args:
        kwargs (dict): _description_
    """

    source = environ.get("SOURCE_NOTIFICATIONS_EVENTS", None)
    if not source:
        return

    try:
        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=json.dumps(data_to_send)
        )
        logger.info(
            "Publicado en MS reporter, source: {} para el contract {}".format(
                source,
                data_to_send.get("contract_id", None)))
        logger.info(data_to_send)
    except Exception as e:
        error = 'Error when notifying transaction {}'.format(
            e)
        logger.info(error)

    return f"The information was successfully sent to {source}"
