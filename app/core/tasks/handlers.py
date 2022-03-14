
import importlib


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
