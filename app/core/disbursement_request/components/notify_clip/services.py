import requests
import logging
import traceback
from os import environ
from app.core.common.utils import get_now
from sentry_sdk import (
    capture_message,
    configure_scope
)
from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    CreditLinesQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        try:
            credit_line = CreditLinesQuerySet.find(
                    {'id': kwargs['disbursement'].credit_line_id})
            credit_request = CreditRequestQuerySet.find(
                {'uuid': credit_line.credit_request_id})

            url = environ.get('CLIP_API_URL') + "/" + credit_request \
                .merchant_disbursement['pre_approval_id']
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': environ.get('CLIP_API_KEY_TOKEN')
            }
            body = {
                'status': '',
                'detail': None,
                'date': get_now()
            }

            if 'pending' in kwargs['params']:
                body['status'] = 'SENT_TO_DISBURSEMENT'
            elif 'failure' in kwargs['params']:
                body['status'] = 'DISBURSED_FAILED'
            elif 'success' in kwargs['params']:
                body['status'] = 'DISBURSED'

            response = requests.patch(
                url=url,
                json=body,
                headers=headers
            )
            print(response)
        except requests.exceptions.RequestException as e:
            error = 'Notify_clip error: {}'.format(
                e
            )
            print(error)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
