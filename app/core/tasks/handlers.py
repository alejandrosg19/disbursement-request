import os
import importlib
import requests
from os import environ
from app.core.disbursement_request.handlers import DisbursementHandler
from config import settings, redis, file_handler
from app.core.common.utils import bytes_to_json, get_now
from celery import shared_task
from constants_and_utils.utils.helpers import recursive_get

from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    ProductsQuerySet,
    DisbursementQuerySet,
    ContactQuerySet,
    PaymentsQuerySet,
    ReverseModelQuerySet,
    PrepaidQuerySet
)
from app.core.common.transaction_notifications import (
    NotifyTransaction
)
from app.core.common.infraestructure.s3_service_provider import (
    S3ServiceProvider
)
from app.core.payments.release_capital import ReleaseCapital
from app.core.common.enums import DisbursementStatus


class TasksHandler:
    """_summary_
    The tasks created here are manual tasks, for testing.
    Returns:
        _type_: _description_
    """

    @staticmethod
    def execute_manual_task(request: dict) -> str:
        """_summary_

        Args:
            request (dict): {
                "location": "app.core.disbursement_request.cron_task",
                "module": "check_notify_applications_close_to_late_or_after"
                }

        Returns:
            str: "Success"
        """
        location = request.get("location", None)
        mdel = request.get("module", None)
        not_task = request.get("not_task", None)

        module = importlib.import_module(location)

        if not_task:
            getattr(module, mdel)()
        else:
            getattr(module, mdel).delay()

        return f"success run {mdel}"

    @staticmethod
    def calculator_api(request: dict) -> str:
        """_summary_

        Args:
            request (dict): {
                }

        Returns:
            str: "Success"
        """
        url = recursive_get(settings.SOURCES,
                            'CALCULATOR.amortization',
                            default=False
                            )
        headers = {
            'Content-Type': 'application/json'
        }
        try:
            response = requests.post(
                url,
                json=request,
                headers=headers
            )
            if response.status_code == 500 or response.status_code == 400:
                return response.text

            return response.json()

        except requests.exceptions.RequestException as e:
            error = 'calculator error calculator_api : {}'.format(e)
            return error

    @staticmethod
    def send_reporter(data) -> str:
        """_summary_

        Args:
            data (dict): {
                "collection": "product",
                }

        Returns:
            str: "Success"
        """
        send_reporter_test.delay(data)
        return "Collections send"

    @staticmethod
    def release_capital(credit_line_id: str) -> str:
        release_capital = ReleaseCapital()
        release_capital.execute(credit_line_id)
        return "Suceess realase"

    @staticmethod
    def run_automatic_transition(credit_line_id: str) -> dict:
        return {}

    @staticmethod
    def manual_update_disbursement(request) -> str:
        disbursement_uuid = request.pop("uuid", None)
        delete_quotas = request.pop("delete_quotas", None)
        delete_disbursement = request.pop("delete_disbursement", None)
        state = request.pop("state", None)
        is_active = request.pop("is_active", None)

        if not disbursement_uuid or not state:
            return "Required state and disbursement_uuid"

        if state not in DisbursementStatus.values():
            return f"State {state} not found"

        disbusement = DisbursementQuerySet.find({"uuid": disbursement_uuid})
        if not disbusement:
            return f"disbusement {disbursement_uuid} not Found"

        record = {
            'uuid': disbursement_uuid
        }
        data_to_update = {
            'flow_state': state,
            **request
        }
        if is_active is not None:
            data_to_update["is_active"] = is_active

        if delete_quotas:
            data_to_update["quotas"] = []

        if delete_disbursement:
            data_to_update["deleted_at"] = get_now(no_time=True)

        DisbursementQuerySet.update(record, data_to_update)

        return "Suceess"

    @staticmethod
    def get_redis_key(redis_key) -> dict:
        """_summary_

        Args:
            data (dict): {
                "collection": "product",
                }

        Returns:
            str: "Success"
        """

        return {
            "data_in_redis": str(redis.get(redis_key)),
            "ttl": redis.ttl(redis_key)
        }

    @staticmethod
    def delete_redis_key(credit_line_id) -> str:
        """_summary_

        Args:
            data (dict): {
                "collection": "product",
                }

        Returns:
            str: "Success"
        """
        DisbursementHandler.clean_data_of_line_in_redis(credit_line_id)
        return f"key {credit_line_id} deleted"

    @staticmethod
    def run_action(request: dict) -> str:
        """_summary_

        Args:
            request (dict): {
                "action": "retention_service",
                "disbursment_uuid": "222"
                }

        Returns:
            str: "Success"
        """
        action = request.get("action", None)
        if not action:
            return "Required component"

        disbursment_uuid = request.get("disbursment_uuid", None)
        disbursment = DisbursementQuerySet.find({
            "uuid": disbursment_uuid
        })

        if not disbursment:
            return f" Disbursment uuid {disbursment_uuid} not found"

        service_location = settings.DISBURSEMENTS_COMPONENTS.format(action)
        module = importlib.import_module(service_location)
        module_instance = getattr(module, 'Service')

        module_instance.run(
            disbursement=disbursment,
            data={},
            product={},
            params={}
        )

        return f"success component {action}"

    @staticmethod
    def get_logs() -> dict:
        most_recent_log_file = file_handler.baseFilename
        logs_content = []

        with open(most_recent_log_file, 'r') as f:
            lines = f.readlines()
            for line in reversed(lines):
                logs_content.append(line.strip())
        return {'logs': logs_content}

    @staticmethod
    def delete_logs() -> dict:
        file_handler.close()
        for i in range(5, 0, -1):
            current_file = f"{settings.FILE_LOGS}.{i}"
            if os.path.exists(current_file):
                os.remove(current_file)
        current_file = f"{settings.FILE_LOGS}"
        if os.path.exists(current_file):
            os.remove(current_file)

        return "Logs deleted"

    @staticmethod
    def meta(request) -> str:
        """_summary_
        """
        file_path = request.get("file_path", None)
        if not file_path:
            return "Required param file_path"

        payment_bucket = environ.get('AWS_PAYMENT_BUCKET', None)
        data = S3ServiceProvider.get(file_path, payment_bucket)
        return bytes_to_json(data)

    @staticmethod
    def purge(params) -> str:
        """_summary_
        Returns:
            str: "Success"
        """
        if params.get("delete"):
            redis.flushall()
            redis.flushdb()
            return "clean"

        return redis.dbsize()


@shared_task
def send_reporter_test(data):
    info = None
    collection = data.get("collection", None)

    if collection == "products":
        info = ProductsQuerySet.find_all(format=True)
    elif collection == "credit_lines":
        info = CreditLinesQuerySet.find_all(query={})
    elif collection == "disbursements":
        info = DisbursementQuerySet.find_all({"deleted_at": None})
    elif collection == "payments":
        info = PaymentsQuerySet.find_all(
            query={"deleted_at": None}, format=True)
    elif collection == "contacts":
        info = ContactQuerySet.find_all()
    elif collection == "revers":
        info = ReverseModelQuerySet.find_all()
    elif collection == "prepaids":
        info = PrepaidQuerySet.find_all()

    else:
        return "Collections not found"

    for record in info:
        NotifyTransaction.notify(record)

    return "Info send"
