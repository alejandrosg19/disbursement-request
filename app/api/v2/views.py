import falcon
from app.core.payments_v2.handlers import PaymentHandler
from config import api
from spectree import Response
from app.api.v2.handle_errors import handle_exceptions_routers
from app.core.disbursement_request.handlers import DisbursementHandler


class PaymentPlanView:
    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Product']
    )
    @handle_exceptions_routers
    def on_post(self, request, response, product_uuid):
        """
        Get all transitions and actions from product
        """
        data = request.media
        params = {
            'contactId': 0,
            'productId': product_uuid
        }
        response.status = falcon.HTTP_200
        info_product = data.pop("productConfig", {})
        product_conf = info_product.get("calculator_config", {})
        if product_conf:
            product_conf["charges"] = info_product["charges"]
        data = DisbursementHandler.payment_plan(params, data, product_conf)
        response.media = data


class PaymentView:
    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Product']
    )
    @handle_exceptions_routers
    def on_post(self, request, response):
        """
        Make payment for purchase
        """
        data = request.media if request.media else {}
        response.status = falcon.HTTP_200
        data = PaymentHandler.make_payment(data)
        response.media = data

    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Product']
    )
    @handle_exceptions_routers
    def on_post_payment_reverse(self, request, response, payment_id):
        """
        Make payment reverse
        """
        # data = request.media if request.media else {}
        response.status = falcon.HTTP_200
        data = PaymentHandler.payment_reverse(payment_id)
        response.media = data
