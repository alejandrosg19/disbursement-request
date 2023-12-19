import json
from os import environ
from functools import wraps
from celery import shared_task
from config import settings, logger
from app.core.common.enums import CreditLineStatus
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
        contract_name, data = NotifyTransaction.validate_and_get_data_base_object(
            object_info
        )

        if not data or not data["contract_id"]:
            return

        detail_notify_transaction = settings.DETAIL_NOTIFY_TRANSACTION.get(
            'default')

        if contract_name == "CreditLinesModel":
            if not data.get("contact_id", None):
                return

            data = NotifyTransaction.get_data_contract_credit_line(
                data
            )

            # Do not send delinquent lines of credit, all others are sent.
            if (not (data.get('state') == CreditLineStatus.ALLOWED.value and data.get('is_blocked'))):
                detail_notify_transaction = (
                    settings.DETAIL_NOTIFY_TRANSACTION.get('line_paid') if
                    data.get('state') == CreditLineStatus.PAID.value else
                    settings.DETAIL_NOTIFY_TRANSACTION.get('line_deleted')
                )

        if contract_name == "DisbursementsModel":
            if not data.get("contact_id", None) or not data.get(
                    "credit_line_id", None):
                return

            data = NotifyTransaction.get_data_contract_disbursement(
                data
            )

            if not data:
                return

            closed_at = data.get("closed_at", None)
            if closed_at:
                data["closed_at"] = ms_to_date(
                    data["closed_at"].get("$date", None)
                )
        if contract_name == "PrepaidsModel" and len(data[
                "items"]["prepaid"]) < 3:
            return

        send_notify_transaction.delay(
            data, contract_name, detail_notify_transaction)

    @staticmethod
    def validate_and_get_data_base_object(object_info: object):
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
            return {}

        data["contract_id"] = settings.NOTIFICACTION_TRANSACTION_CONFIG.get(
            contract_name, None)
        data["deleted_at"] = data.get("deleted_at", None)
        if data["deleted_at"] in ["None", "Null", "none", "False", False]:
            data["deleted_at"] = None

        return contract_name, data

    @staticmethod
    def get_data_contract_credit_line(data: dict) -> dict:
        delete_at_credit_line = data.get("deleted_at", {})
        if delete_at_credit_line:
            data["deleted_at"] = ms_to_date(
                delete_at_credit_line.get("$date", None))

        return data

    @staticmethod
    def get_data_contract_disbursement(data: dict) -> dict:
        delete_at_disbursement = data.get("deleted_at", {})
        if delete_at_disbursement:
            delete_at_disbursement = delete_at_disbursement.get(
                "$date", None)

        flow_state = data.get("flow_state", "0")
        valid_status = [
            DisbursementStatus.DISBURSED.value,
            DisbursementStatus.PAID.value
        ]
        if flow_state not in valid_status and not delete_at_disbursement:
            logger.info(f"No publicado por flow_state: {flow_state}")
            return {}

        if delete_at_disbursement:
            data["deleted_at"] = ms_to_date(delete_at_disbursement)

        for quota in data.get("quotas", []):
            quota["is_late"] = quota["is_late"] in ["1", 1, "True", "true"]

        return data


@shared_task
def send_notify_transaction(data_to_send: dict,
                            contract_name=None,
                            detail_type='Notification'):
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
            detail_type=detail_type,
            detail=json.dumps(data_to_send)
        )
        logger.info(
            "Publicado en MS reporter, source: {} para {} detail_type {} contract {}".format(
                source,
                contract_name,
                detail_type,
                data_to_send.get("contract_id", None)))
        logger.info(data_to_send)
    except Exception as e:
        error = 'Error when notifying transaction {}'.format(
            e)
        logger.info(error)

    return f"The information was successfully sent to {source}"
