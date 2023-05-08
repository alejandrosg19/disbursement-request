from app.core.common.helpers import get_base_records


class DisbursementHandler:
    @staticmethod
    def payment_plan(params: dict) -> dict:
        """_summary_

        Args:
            params (dict): _description_

        Returns:
            dict: _description_
        """
        return {}
        _, product, _ = get_base_records({'productId': params['productId']})
