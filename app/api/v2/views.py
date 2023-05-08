import falcon
from config import api
from spectree import Response
from app.api.v2.handle_errors import handle_exceptions_routers
from app.core.disbursement_request_v2.handlers import DisbursementHandler


class PaymentPlanView:
    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Product']
    )
    @handle_exceptions_routers
    def on_post(self, request, response):
        """
        Get all transitions and actions from product
        """
        response.status = falcon.HTTP_200
        data = DisbursementHandler.payment_plan(request)
        response.media = data
