import importlib
import requests
from config import settings
from constants_and_utils.utils.helpers import recursive_get


class TasksHandler:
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

        module = importlib.import_module(location)

        getattr(module, mdel).delay()
        return f"success run {mdel}"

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
            error = 'calculator error: {}, confi: {}'.format(
                e,
            )
            return error
