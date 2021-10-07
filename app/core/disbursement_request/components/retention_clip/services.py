import requests
import logging
import traceback
from os import environ
from app.core.common.utils import format_mongo_object
from sentry_sdk import (
    capture_message,
    configure_scope
)
from app.core.common.infraestructure.queryset import (
    CreditLinesQuerySet,
    CreditRequestQuerySet
)


class Service:
    @staticmethod
    def run(**kwargs):
        try:
            disbursement = format_mongo_object(kwargs['disbursement'])

            credit_line = format_mongo_object(CreditLinesQuerySet.find(
                {'id': disbursement['credit_line_id']}))
            credit_request = format_mongo_object(CreditRequestQuerySet.find(
                {'code': credit_line['credit_request_id']}))

            # TODO URL waiting for URL holds
            url = environ.get('CLIP_RETENTION_URL')

            merchant_disbursement = credit_request.get('merchant-disbursement',
                                                       None)

            body = {
                'disbursement_id': disbursement['id'],
                'product_id': disbursement['product_id'],
                'credit_line_id': disbursement['credit_line_id'],
                'credit_request': credit_line['credit_request_id'],
                'meta': merchant_disbursement,
                'refinanced_with_line': "0",
                'loan_id': None,  # TODO Validate info loan
                'creates_at': disbursement.get('created_at', None),
                'updated_at': disbursement.get('updated_at', None),
                'deleted_at': disbursement.get('deleted_at', None)
            }

            requests.post(
                url=url,
                json=body
            )

        except requests.exceptions.RequestException as e:
            error = 'Retention_clip error: {}'.format(
                e
            )
            print(error)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
