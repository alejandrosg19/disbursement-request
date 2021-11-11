import requests
import logging
import traceback
from app.core.common.exceptions import NotDataCreditRequest
from app.core.common.utils import format_mongo_object, format_date_rfc_3339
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
            credit_line_id = disbursement['credit_line_id']

            credit_line = format_mongo_object(CreditLinesQuerySet.find(
                {'id': credit_line_id}))
            credit_request = format_mongo_object(CreditRequestQuerySet.find(
                {'code': credit_line['credit_request_id']}))

            url = credit_request['product_config'][
                'retention_service']['service_url']

            merchant_disbursement = credit_request.get('merchant_disbursement',
                                                       None)

            if not merchant_disbursement:
                error = f"""Credit request id:
                 {credit_line['credit_request_id']},
                 does not have merchant_disbursement"""
                logging.error(error)
                raise NotDataCreditRequest

            merchant_disbursement['provider_loan_id'] = disbursement['id']

            merchant_disbursement['disbursed_at'] = format_date_rfc_3339(
                disbursement.get('plan_start_date', None))

            merchant_disbursement['ends_at'] = format_date_rfc_3339(
                disbursement.get('plan_finish_date', None))

            merchant_disbursement["contract_signed_at"] = format_date_rfc_3339(
                merchant_disbursement["contract_signed_at"])

            body = {
                'disbursement_id': disbursement['id'],
                'product_id': disbursement['product_id'],
                'credit_line_id': credit_line_id,
                'credit_request': credit_line['credit_request_id'],
                'meta': merchant_disbursement,
                'refinanced_with_line': "0",
                'loan_id': None,  # TODO Validate info loan
                'creates_at': disbursement.get('created_at', None),
                'updated_at': disbursement.get('updated_at', None),
                'deleted_at': disbursement.get('deleted_at', None)
            }
            print('data before to be send to clip')
            print(url)
            print(body)
            response = requests.post(
                url=url,
                json=body,
                headers={
                    'Content-Type': 'application/json'
                }
            )

            response.raise_for_status()
            return kwargs['disbursement']

        except requests.exceptions.RequestException as e:
            error = 'Retention_clip error: {}'.format(
                e
            )
            print(traceback.format_exc())
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
response = requests.post(
    url='https://retention-service.sg-centeo.mx/api/v1/disbursement',
    json={}
)