import json
from app.core.common.enums import UpdateCreditRequestTypes
from app.core.common.infraestructure.utils import disbursement_utils
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    UpdateCreditRequestQuerySet
)
from app.core.common.exceptions import (
    UpdateRequestPending,
    ThereAreNoActiveLines,
    CreditRequestNotFound,
    NoDataReceivedToUpdate,
    UpdateRequestsNotFound,
    AddingMoreConstantsIsNotAllowed,
)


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

    @staticmethod
    def create_update_request(code: str, data: dict) -> dict:
        data_update = data.get('constants', {})
        credit_request = CreditRequestQuerySet.find({'code': code})

        if not credit_request:
            raise CreditRequestNotFound

        lines_active = CreditLinesQuerySet.filter_records(
            {'credit_request_id': code, 'is_active': True}, {'uid'})

        if not lines_active:
            raise ThereAreNoActiveLines(code)

        if not data_update:
            raise NoDataReceivedToUpdate

        update_request = UpdateCreditRequestQuerySet.find(
            {'code_credit_request': code,
             'status': UpdateCreditRequestTypes.PENDING.value})

        if update_request:
            raise UpdateRequestPending(code)

        previous_data = credit_request['product_config']\
            .get('calculator_config', {}).get('calculator_values', {}).get('constants', {})

        new_contants = [constant for constant in data_update.keys()
                        if constant not in list(previous_data.keys())]

        if new_contants:
            raise AddingMoreConstantsIsNotAllowed(new_contants)

        previous_credit_request = json.loads(credit_request.to_json())
        previous_credit_request.pop('_id')
        data_to_save = {
            'uid': disbursement_utils.get_random_number(9, UpdateCreditRequestQuerySet),
            'code_credit_request': code,
            'status': UpdateCreditRequestTypes.PENDING.value,
            'data_to_update': {'constants': data_update},
            'previous_credit_request': previous_credit_request,
        }

        result = UpdateCreditRequestQuerySet.save_record(data_to_save)

        return {
            "request_update": result.uid,
            "msg": "update request created successfully"
        }

    @staticmethod
    def get_update_request(params: dict) -> dict:
        query = dict(filter(lambda item: 'uid' in item, params.items()))

        result_paginator = UpdateCreditRequestQuerySet.find_and_return_paginator(
            params,
            query,
            not_object=True)

        if not result_paginator['requests_update']:
            raise UpdateRequestsNotFound

        return result_paginator
