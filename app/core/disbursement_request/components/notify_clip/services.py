import datetime
# import json
from app.core.common.utils import format_mongo_object
from app.core.common.exceptions import StatusClipNotFound
from app.core.common.enums import StatusToNotifyClip, ClipStates
from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    CreditLinesQuerySet
)
# from app.core.common.infraestructure.sns_service_provider import (
#     SNSServiceProvider
# )


class Service:
    @staticmethod
    def run(**kwargs):
        credit_line = CreditLinesQuerySet.find({
            'id': kwargs['disbursement'].credit_line_id
        })
        credit_request = format_mongo_object(CreditRequestQuerySet.find(
            {'code': credit_line.credit_request_id}))

        merchant_disbursement = credit_request.get('merchant_disbursement',
                                                   None)

        body = {
            "preapproval_uuid": (
                merchant_disbursement['pre_approval_id']),
            "status": "",
            "detail": None,
            "date": datetime.datetime.now().isoformat()
        }

        status = {
            StatusToNotifyClip.pending.value: ClipStates.IN_ANALYSIS.value,
            StatusToNotifyClip.failure.value: ClipStates.DISBURSED_FAILED.value,
            StatusToNotifyClip.success.value: ClipStates.DISBURSED.value
        }

        if kwargs['params'][0] in list(status.keys()):
            body['status'] = status[kwargs['params'][0]]
        else:
            raise StatusClipNotFound

        # TODO waiting for 'topic' to send message_____________________________
        # SNSServiceProvider.publish(topic, json.dumps(body), '')

        return kwargs['disbursement']
