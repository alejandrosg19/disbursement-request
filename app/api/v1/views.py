import json
import falcon
import traceback
from pydantic import errors

from spectree import Response
from config import api
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.credit_line.handlers import CreditLineHandler
from .serializers import CreateDisbursementSerializer
from .serializers import PaymentPlanSerializer
from .serializers import CreateCreditLineSerializer


def _handle_exception(error, back_trace):
    server_error = None
    message = None
    if hasattr(error, 'code'):
        message = {
            'code': error.code,
            'message': error.message
        }
        server_error: False
    else:
        message = {
            'message': str(back_trace)
        }
        server_error: True
    return (message, server_error)


class ApplicationView:
    @api.validate(
        json=CreateDisbursementSerializer,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['api']
    )
    def on_post(self, request, response, contactId, productId):
        data = request.media
        params = {
            'contactId': contactId,
            'productId': productId
        }
        try:
            result = DisbursementHandler.create_disbursement(params, data)
            response.status = falcon.HTTP_200
            response.context['response'] = result
        except Exception as e:
            message, server_error = _handle_exception(
                e, traceback.format_exc())
            response.status = falcon.HTTP_500 if server_error else falcon.HTTP_400
            response.media = message


class ApplicationPaymentPlanView:
    @api.validate(
        json=PaymentPlanSerializer,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['api']
    )
    def on_post(self, request, response, productId):
        data = request.media
        params = {
            'productId': productId
        }
        try:
            result = DisbursementHandler.payment_plan(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            message, server_error = _handle_exception(
                e, traceback.format_exc())
            response.status = falcon.HTTP_500 if server_error else falcon.HTTP_400
            response.media = message


class ApplicationTransitionView:

    def on_get(self, request, response, contactId, disbursedId, state):
        data = request.media if request.media else {}
        params = {
            'contactId': contactId,
            'disbursedId': disbursedId,
            'state': state,
        }
        try:
            result = DisbursementHandler.change_state(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            message, server_error = _handle_exception(
                e, traceback.format_exc())
            response.status = falcon.HTTP_500 if server_error else falcon.HTTP_400
            response.media = message


class CreditLineView:
    @api.validate(
        json=CreateCreditLineSerializer,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['api']
    )
    def on_post(self, request, response, contactId, productId):
        data = request.media
        params = {
            'contactId': contactId,
            'productId': productId
        }
        try:
            result = CreditLineHandler.create(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            message, server_error = _handle_exception(
                e, traceback.format_exc())
            response.status = falcon.HTTP_500 if server_error else falcon.HTTP_400
            response.media = message


class HealthViews:
    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Meta']
    )
    def on_get(self, request, response):
        output = {
            "status": os.getenv('TITLE')
        }
        response.body = json.dumps(output)
        response.status = falcon.HTTP_200
