from app.core.common.services import CreditRequestApi
from app.core.common.exceptions import NotDataCreditRequest
from app.core.common.infraestructure.queryset import CreditRequestQuerySet


class CreditProccess:
    @staticmethod
    def find_and_save_credit_request(credit_request_code,
                                     info_credit_reuqest: dict = None
                                     ) -> object:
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
        credit_request = CreditRequestQuerySet.find(
            {"code": credit_request_code})
        if credit_request:
            return credit_request

        if info_credit_reuqest:
            return info_credit_reuqest

        info_credit = CreditRequestApi._get_data(credit_request_code)
        data = info_credit.get("data", None)
        if not data:
            raise NotDataCreditRequest

        query = {
            "code": data.get("code", None)
        }

        credit_request = CreditRequestQuerySet.find(query)

        if not credit_request:
            credit_request = CreditRequestQuerySet.save_data(data)

        return credit_request
