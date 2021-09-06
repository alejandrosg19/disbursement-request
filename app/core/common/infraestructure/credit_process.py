from app.core.common.services import CreditRequestApi
from app.core.common.exceptions import NotDataCreditRequest
from app.core.common.infraestructure.queryset import CreditRequestQuerySet


class CreditProccess:
    @staticmethod
    def find_credit_request(credit_request_code) -> object:
        """[summary]
​
        Args:
            query (dict): {
                "credit_request_code": "529943761"
            }
​
        Returns:
            object: [description]
        """
        if not credit_request_code:
            return None

        query = {
            'code': credit_request_code
        }

        credit_request = CreditRequestQuerySet.find(query)

        if not credit_request:
            credit_request = CreditProccess.get_or_save_from_api(
                credit_request_code)

        return credit_request['code'] if credit_request else None

    @staticmethod
    def get_or_save_from_api(credit_request_code: str) -> object:
        """[summary]
​
        Args:
            "credit_request_code": "529943761"
​
        Raises:
            NotDataCreditRequest: [description]
​
        Returns:
            object: [description]
        """
        info_credit_request = CreditRequestApi._get_data()
        data = info_credit_request.get('data', None)

        if not data:
            raise NotDataCreditRequest

        try:
            credit_request_to_save = next(
                item for item in data if item['code'] == credit_request_code)
        except Exception:
            raise NotDataCreditRequest

        query = {
            'code': credit_request_to_save['code']
        }

        credit_request = CreditRequestQuerySet.find(query)

        if not credit_request:
            credit_request = CreditRequestQuerySet.save_data(
                credit_request_to_save)

        return credit_request
