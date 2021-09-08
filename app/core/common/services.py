import requests
import logging
import traceback
from os import environ
from app.core.common.infraestructure.queryset import ProductsQuerySet
from sentry_sdk import (
    capture_message,
    configure_scope
)
GENERA_CONTENT_TYPE = "application/json"


class ProductsApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE
    }

    @staticmethod
    def set_all_products():
        all_products_data = ProductsApi._get_data()
        ProductsApi._overwrite_product_data(all_products_data)

    @staticmethod
    def _get_data():
        url = environ.get('PRODUCT_REQUEST_URL')
        try:
            response = requests.get(
                url=url,
                headers=ProductsApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "product request error {}".format(e)
            with configure_scope as scope:
                scope.set_extra("errors", str(3))
                scope.set_extra("back_trace", traceback.format_exc())
                capture_message(e)
                logging.error(str(e))
            raise RuntimeError(error)

    @staticmethod
    def _overwrite_product_data(all_data):
        ProductsQuerySet.drop_collection()

        for product in all_data['data']:
            ProductsQuerySet.save_record(product)


class CreditRequestApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE
    }

    @staticmethod
    def _get_data():
        url = environ.get('CREDIT_REQUEST_URL')
        try:
            response = requests.get(
                url=url,
                headers=CreditRequestApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "credit request error {}".format(e)
            with configure_scope as scope:
                scope.set_extra("errors", str(3))
                scope.set_extra("back_trace", traceback.format_exc())
                capture_message(e)
                logging.error(str(e))
            raise RuntimeError(error)


class ClipApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE,
        'x-api-key': environ.get("CLIP_API_KEY_TOKEN")
    }

    @staticmethod
    def update_prepaid(body, pre_approval_id):
        url = environ.get('CLIP_API_URL') + "/" + pre_approval_id
        try:
            response = requests.patch(
                url,
                json=body,
                headers=ClipApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = 'Notify_clip error: {}'.format(
                e
            )
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
