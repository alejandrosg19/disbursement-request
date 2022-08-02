import requests
import logging
import traceback
from os import environ
from config import settings
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.exceptions import ProductMissingFlags, URLNotFound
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
        """[summary]

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """
        url = environ.get('PRODUCT_REQUEST_URL', None)

        if not url:
            raise URLNotFound("product_request")

        params = {
            "is_current": "true"
        }
        try:
            response = requests.get(
                url=url,
                params=params,
                headers=ProductsApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "product request error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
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
    def _get_data(code: str):
        """[summary]

        Args:
            code (str): ""

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """
        credit_request_url = environ.get('CREDIT_REQUEST_URL', None)

        if not credit_request_url:
            raise URLNotFound("credit_request")

        url = "{}{}".format(
            credit_request_url,
            code
        )

        try:
            response = requests.get(
                url=url,
                headers=CreditRequestApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "credit request error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
            raise RuntimeError(error)


class ClipApi:

    @staticmethod
    def update_prepaid(**kwargs):
        """[summary]
        Args:
            kwargs:
                body: {},
                pre_approval_id: str,
                host_url=product: str,
                api_key=product: str

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """

        headers = {
            'Content-Type': GENERA_CONTENT_TYPE,
            'x-api-key': kwargs['api_key']
        }

        url = "{}{}{}".format(
            kwargs['host_url'],
            "/loans/preapproval/",
            kwargs['pre_approval_id']
        )

        try:
            response = requests.patch(
                url,
                json=kwargs['body'],
                headers=headers
            )
            return response.json()

        except requests.exceptions.RequestException as e:
            error = 'Clip api error: {}'.format(
                e
            )
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
            raise RuntimeError(error)

    @staticmethod
    def get_info_auth_api_clip(product: object) -> dict:
        """[summary]

        Args:
            product (object): object

        Raises:
            ProductMissingFlags:

        Returns:
            dict:
        """

        product_values = dir(product)

        if "retention_service" not in product_values:
            raise ProductMissingFlags("retention_service")

        conf_retention = product.retention_service
        config = {}

        for value in settings.PRODUCT_CONFIG_VALUES:
            if value not in conf_retention:
                raise ProductMissingFlags(value)
            config[value] = conf_retention[value]

        return config


class OtpServiceApi:

    @staticmethod
    def get_otp(otp_code):
        """[summary]

        Args:
            otp_code ([type]): 11212

        Raises:
            URLNotFound: [description]
            RuntimeError: [description]

        Returns:
            [type]: [description]
        """

        url = recursive_get(settings.SOURCES,
                            'OTP_API.get_code',
                            default=False
                            )
        source = url.replace("code_otp", str(otp_code))

        try:
            response = requests.get(
                url=source,
            )
            return response.status_code, response.json()

        except requests.exceptions.RequestException as e:
            logging.exception('RequestExeption')
            raise e

    @staticmethod
    def post_otp(otp_code: str, body: dict):
        """[summary]

        Args:
            otp_code ([type]): 11212

        Raises:
            URLNotFound: [description]
            RuntimeError: [description]

        Returns:
            [type]: [description]
        """

        url = recursive_get(settings.SOURCES,
                            'OTP_API.update_code',
                            default=False
                            )
        source = url.replace("code_otp", str(otp_code))

        try:
            response = requests.post(
                url=source,
                json=body
            )
            return response.status_code, response.json()

        except requests.exceptions.RequestException as e:
            logging.exception('RequestExeption')
            raise e

    @staticmethod
    def _overwrite_product_data(all_data):
        ProductsQuerySet.drop_collection()

        for product in all_data['data']:
            ProductsQuerySet.save_record(product)


class MsExtractsApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE
    }

    @staticmethod
    def save_extract(body: dict) -> dict:
        """_summary_

        Args:
            body (dict): {}

        Raises:
            URLNotFound: _description_
            RuntimeError: _description_

        Returns:
            dict: _description_
        """
        url = recursive_get(settings.SOURCES,
                            'MS_EXTRACT.store_extract',
                            default=False
                            )
        if not environ.get('MS_EXTRACTS_URL', None):
            return

        try:
            response = requests.post(
                url=url,
                json=body,
                headers=MsExtractsApi.headers
            )
            if response.status_code != 200:
                error = "Ms extract request error {}".format(response.text)
                with configure_scope() as scope:
                    scope.set_extra("errors", str(error))
                    scope.set_extra("back_trace", str(traceback.format_exc()))
                    capture_message(error)
                    logging.error(str(error))
                raise RuntimeError(error)

        except requests.exceptions.RequestException as e:
            error = "ms extract error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
            raise RuntimeError(error)


class BankAccountApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE,
        'x-api-key': environ.get(
            'SERVICE_BANK_ACCOUNT_API_KEY', None)
    }

    @staticmethod
    def get_data_info_bank(document: str):
        """[summary]

        Args:
            code (str): ""

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """
        params = {
            "nid": document,
            "accounts_active": True,
        }
        bank_account_url = recursive_get(settings.SOURCES,
                                         'BANK_API.get_bank',
                                         default=False
                                         )
        if not bank_account_url:
            raise URLNotFound("bank_account")
        try:
            response = requests.get(
                url=bank_account_url,
                params=params,
                headers=BankAccountApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "bank account error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
            raise RuntimeError(error)


class StpApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE,
    }

    @staticmethod
    def get_stp_account(document: str):
        """[summary]

        Args:
            code (str): ""

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """
        source = recursive_get(settings.SOURCES,
                               'STP_SERVICE.get_stp',
                               default=False
                               )
        url = "{}{}".format(source, document)

        if not environ.get('MS_EXTRACTS_URL', None):
            return

        try:
            response = requests.get(
                url=url,
                headers=StpApi.headers
            )
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "stp account error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
        return {}


class DispersionApi:

    headers = {
        'Content-Type': GENERA_CONTENT_TYPE
    }

    @staticmethod
    def get_origin_bank(company_uuid: str):
        """[summary]

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """
        url = environ.get('DISPERSION_SERVICE_URL', None)

        if not url:
            return {}

        url_service = recursive_get(
            settings.SOURCES,
            'DISPERSION_SERVICE.get_bank_origen',
            default=''
        ).replace("id_company", company_uuid)
        try:
            response = requests.get(
                url=url_service,
                headers=DispersionApi.headers
            )
            if response.status_code != 200:
                return {}

            return response.json()
        except requests.exceptions.RequestException as e:
            error = "product request error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
            return {}


class ExternalApi:
    headers = {
        'Content-Type': GENERA_CONTENT_TYPE,
    }

    @staticmethod
    def send_data(url: str, data: str):
        """[summary]

        Args:
            code (str): ""

        Raises:
            RuntimeError:

        Returns:
            [type]: dict
        """
        try:
            response = requests.post(
                url=url,
                json=data
            )
            capture_message("data enviada {} respuesta: {}".format(
                data,
                response.json()
            ))
            print("data enviada {} respuesta: {}".format(
                data,
                response.json()
            ))
            return response.json()
        except requests.exceptions.RequestException as e:
            error = "stp account error {}".format(e)
            with configure_scope() as scope:
                scope.set_extra("errors", str(error))
                scope.set_extra("back_trace", str(traceback.format_exc()))
                capture_message(error)
                logging.error(str(error))
        return {}
