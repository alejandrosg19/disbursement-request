from app.core.common.exceptions import CreditRequestNotFound
from app.core.common.infraestructure.queryset import CreditRequestQuerySet


class CreditRequestHandler:

    @staticmethod
    def get_credit_request(params: dict) -> dict:
        query = dict(filter(lambda item: 'code' in item, params.items()))
        result_paginator = CreditRequestQuerySet.find_and_return_paginator(
            params,
            query,
            not_object=True)

        if not result_paginator['credit_request']:
            raise CreditRequestNotFound

        return result_paginator
