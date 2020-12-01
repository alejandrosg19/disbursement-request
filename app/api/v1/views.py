import json
import falcon

from spectree import Response
from config import api
from app.core.disbursement_request.handlers import DisbursementHandler
from .serializers import CreateDisbursementSerializer
from .serializers import PaymentPlanSerializer

class ApplicationCreateView:
    @api.validate(
        json=CreateDisbursementSerializer,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['api']
    )
    def on_post(self, request, response, contactId, productId):
        data =request.media
        params = {
            'contactId': contactId,
            'productId': productId
        }
        try:
            result = DisbursementHandler.create_disbursement(params, data)
            response.status = falcon.HTTP_200
            response.context['response'] = result
        except Exception as e:
            output = {
                'message': str(e),
                'code': 1000
            }
            response.status = falcon.HTTP_400
            response.media = output

class ApplicationPaymentPlanView:
    @api.validate(
        json=PaymentPlanSerializer,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['api']
    )
    def on_post(self, request, response, productId):
        data =request.media
        params = {
            'productId': productId
        }
        try:
            result = DisbursementHandler.payment_plan(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            output = {
                'message': str(e),
                'code': 1000
            }
            response.status = falcon.HTTP_400
            response.media = output




class HealthViews:
    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Meta']
    )
    def on_get(self, request, response):
        output={
            "status": os.getenv('TITLE')
        }
        response.body = json.dumps(output)
        response.status = falcon.HTTP_200