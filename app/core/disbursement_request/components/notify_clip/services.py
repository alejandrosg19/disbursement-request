import logging
import traceback

from sentry_sdk import capture_message, configure_scope
from app.core.common.infraestructure.event_bridge_service_provider import EventBridgeServiceProvider
import json
from app.core.common.utils import format_mongo_object
from app.core.common.exceptions import StatusClipNotFound
from app.core.common.enums import StatusToNotifyClip, ClipStates
from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    CreditLinesQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        credit_line = CreditLinesQuerySet.find({
            'id': kwargs['disbursement'].credit_line_id
        })
        credit_request = format_mongo_object(CreditRequestQuerySet.find(
            {'code': credit_line.credit_request_id}))

        contact = credit_request['contact']
        disbursement = kwargs['disbursement']

        body = {
            "to": [
                contact['email']
            ],
            "status": "",
            "template_name": None,
            "template_model": {
                "name": "{} {}".format(contact.get("first_name", ""), contact.get("last_name", "")),
                "amount": credit_line.amount_allowed,
                "date_paid": str(disbursement.closed_at)
            }
        }

        status = {
            StatusToNotifyClip.payed.value: ClipStates.PAYED.value
        }

        if kwargs['params'][0] in list(status.keys()):
            body['status'] = status[kwargs['params'][0]]
            body['template_name'] = kwargs['params'][0]
        else:
            raise StatusClipNotFound

        try:
            EventBridgeServiceProvider.put_events(
                source='comunications.centeo.email.sendgrid',
                detail_type='Notification',
                detail=json.dumps(body)
            )
        except Exception as e:
            error = 'Notify clip error {}'.format(e)
            print(error)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                scope.set_extra('data send', str(body))
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)

        return disbursement
