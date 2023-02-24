import json
from config import settings
from app.core.common.enums import UpdateCreditRequestTypes
from app.core.common.infraestructure.utils import disbursement_utils
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    UpdateCreditRequestQuerySet
)
from app.core.common.exceptions import (
    NoStatusReceived,
    UpdateRequestPending,
    ThereAreNoActiveLines,
    UpdateRequestNotFound,
    CreditRequestNotFound,
    NoDataReceivedToUpdate,
    UpdateRequestsNotFound,
    UpdateRequestNotPendingDStatus,
    AddingMoreConstantsIsNotAllowed,
    StatusNotAllowedForUpdateRequest,
)


class CreditRequestHandler:

    @staticmethod
    def get_credit_request(params: dict) -> dict:
        """_summary_

        Args:
            params (dict): code, perPage, pageNumber

        Raises:
            CreditRequestNotFound

        Returns:
            dict: credit request
        """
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
        """_summary_

        Args:
            code (str): code credit request
            data (dict): data to update

        Raises:
            CreditRequestNotFound
            ThereAreNoActiveLines
            NoDataReceivedToUpdate
            UpdateRequestPending
            AddingMoreConstantsIsNotAllowed

        Returns:
            dict: update request created successfully
        """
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
        """_summary_

        Args:
            params (dict): code, perPage, pageNumber

        Raises:
            UpdateRequestsNotFound

        Returns:
            dict: list update requests
        """
        query = {}

        for key, value in params.items():
            if key not in settings.PARAMS_PAGINATOR:
                query[key] = value

        result_paginator = UpdateCreditRequestQuerySet.find_and_return_paginator(
            params,
            query,
            not_object=True)

        if not result_paginator['update_requests']:
            raise UpdateRequestsNotFound

        return result_paginator

    @staticmethod
    def accept_denny_update_request(uid: str, data: dict):
        """_summary_

        Args:
            uid (str): uid update request
            data (dict): state of update request

        Raises:
            NoStatusReceived
            StatusNotAllowedForUpdateRequest
            UpdateRequestNotFound
            ThereAreNoActiveLines

        Returns:
            dict
        """
        state = data.get('status', None)

        if not state:
            raise NoStatusReceived

        allowed_states = [UpdateCreditRequestTypes.REJECTED.value,
                          UpdateCreditRequestTypes.ACCEPTED.value]

        if state not in allowed_states:
            raise StatusNotAllowedForUpdateRequest(state, allowed_states)

        request_update = UpdateCreditRequestQuerySet.find(
            {'uid': uid})

        if not request_update:
            raise UpdateRequestNotFound

        if request_update.status in allowed_states:
            raise UpdateRequestNotPendingDStatus(request_update.status)

        UpdateCreditRequestQuerySet.update({'uid': uid}, {'status': state})

        if state == UpdateCreditRequestTypes.REJECTED.value:
            return {
                'uid': uid,
                'msg': 'request update rejected successfully'
            }

        code_credit_request = request_update.code_credit_request
        lines_active = CreditLinesQuerySet.filter_records(
            {'credit_request_id': code_credit_request, 'is_active': True}, {'uid'})

        if not lines_active:
            raise ThereAreNoActiveLines(code_credit_request)

        data_update = request_update.data_to_update.get('constants')
        field_query = "{}{}".format(
            "set__",
            settings.PATH_CONSTANTS_CREDIT_REQUEST.replace('.', '__')
        )
        query_update = disbursement_utils \
            .query_update_calculator_config(field_query, data_update)

        CreditRequestQuerySet.update({'code': code_credit_request}, query_update)

        return {
                'uid': uid,
                'code_credit_request': code_credit_request,
                'data_update': data_update,
                'msg': 'update request accepted successfully'
        }
