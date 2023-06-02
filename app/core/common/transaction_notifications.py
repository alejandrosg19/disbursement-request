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
            error = f"handle_exceptions_notify error {e}"
            logger.error(error)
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
            delete_at_credit_line = data.get("deleted_at", {})
            if delete_at_credit_line:
                data["deleted_at"] = ms_to_date(
                    delete_at_credit_line.get("$date", None))

        if contract_name == "DisbursementsModel":
            if not data.get("contact_id", None) or not data.get(
                    "credit_line_id", None):
                return

            delete_at_disbursement = data.get(
                "deleted_at", {})
            if delete_at_disbursement:
                delete_at_disbursement = delete_at_disbursement.get(
                    "$date", None)

            flow_state = data.get("flow_state", "0")
            if flow_state not in [
                    DisbursementStatus.DISBURSED.value,
                    DisbursementStatus.PAID.value]:
                if not delete_at_disbursement:
                    logger.info(f"No publicado por flow_state: {flow_state}")
                    return

            if delete_at_disbursement:
                data["deleted_at"] = ms_to_date(delete_at_disbursement)

            for quota in data.get("quotas", []):
                quota["is_late"] = quota["is_late"] in ["1", 1, "True", "true"]

        if contract_name == "PrepaidsModel":
            if len(data["items"]["prepaid"]) < 3:  # TODO change, make dinamyc
                return

        send_notify_transaction.delay(data, contract_name)


@shared_task
def send_notify_transaction(data_to_send: dict, contract_name=None):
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
            "Publicado en MS reporter, source: {} para {} contract {}".format(
                source,
                contract_name,
                data_to_send.get("contract_id", None)))
        logger.info(data_to_send)
    except Exception as e:
        error = 'Error when notifying transaction {}'.format(
            e)
        logger.info(error)

    return f"The information was successfully sent to {source}"
