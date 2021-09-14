import datetime
from app.core.common.services import ClipApi
from app.core.common.exceptions import StatusClipNotFound
from app.core.common.enums import StatusToNotifyClip, ClipStates
from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    CreditLinesQuerySet,
    ProductsQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        credit_line = CreditLinesQuerySet.find({
            'id': kwargs['disbursement'].credit_line_id
        })
        credit_request = CreditRequestQuerySet.find(
            {'code': credit_line.credit_request_id})

        product_config = ClipApi.get_info_auth_api_clip(
            ProductsQuerySet.find({'uuid': credit_line.product_id}))

        body = {
            'status': '',
            'detail': None,
            'date': datetime.datetime.now().isoformat()
        }

        status = {
            StatusToNotifyClip.pending.value: ClipStates.CANCELED.value,
            StatusToNotifyClip.failure.value: ClipStates.DISBURSED_FAILED.value,
            StatusToNotifyClip.success.value: ClipStates.CANCELED.value
        }

        if kwargs['params'][0] in list(status.keys()):
            body['status'] = status[kwargs['params'][0]]
        else:
            raise StatusClipNotFound

        ClipApi.update_prepaid(
            body=body,
            pre_approval_id=(
                credit_request.merchant_disbursement['pre_approval_id']),
            host_url=product_config['host_url'],
            api_key=product_config['api_key']
        )
