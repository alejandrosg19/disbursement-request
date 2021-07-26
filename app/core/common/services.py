import requests

from os import environ
from constants_and_utils.utils.helpers import recursive_get

from config import (
    redis, settings
)
from app.core.common.infraestructure.queryset import ProductsQuerySet


class ProductsApi:
    API_TOKEN_REDIS_KEY = 'product_api_token'

    @staticmethod
    def set_all_products():
        query = """{
                all_products (all_versions:false) {
                    uuid
                    slug
                    version
                    product_type
                    name
                    description
                    product_type
                    is_on
                    is_active
                    is_current
                    currency
                    installments
                    min_loan_value
                    max_loan_value
                    allow_capital_reuse
                    calculator_version
                    constants
                    period
                    output
                    approximate_request_amount
                    corporate_data {
                        nit
                        bank_accounts {
                            edges {
                                node {
                                    uuid
                                    name
                                    bank_uuid
                                    account_type_id
                                    account_number
                                    number
                                }
                            }
                        }
                    }
                    settings {
                        edges {
                            node {
                                uuid
                                section
                                description
                                value
                            }
                        }
                    }
                    sub_products {
                        edges {
                            node {
                                uuid
                                name
                                slug
                                installments
                                params
                                formulas
                                constants
                                transition_flow_states
                                sub_products {
                                    edges {
                                        node {
                                            uuid
                                            name
                                            slug
                                            installments
                                            params
                                            formulas
                                            constants
                                            transition_flow_states
                                        }
                                    }
                                }
                            }
                        }
                    }
                    company {
                        uuid
                        name
                        description
                    }
                }
            }"""

        query = {
            'query': query
        }
        all_products_data = ProductsApi._get_data(query)
        ProductsApi._overwrite_product_data(all_products_data)

    @staticmethod
    def _get_data(query):
        auth_token = ProductsApi._get_product_api_token()

        url = recursive_get(settings.SOURCES,
                            'PRODUCTS_API.get_products',
                            default=False,
                            )
        headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer {}'.format(auth_token)
        }
        response = requests.post(
            url,
            json=query,
            headers=headers
        )
        return response.json()

    @staticmethod
    def _get_product_api_token():
        token = redis.get(ProductsApi.API_TOKEN_REDIS_KEY)
        if token is not None:
            token = token.decode('utf-8')
        else:
            data = ProductsApi._login()
            token = data['data']['access_token']
            expires = data['data']['expires_in'] - 1
            redis.set(
                ProductsApi.API_TOKEN_REDIS_KEY,
                token,
                ex=expires * 60
            )

        return token

    @staticmethod
    def _login():
        url = recursive_get(settings.SOURCES,
                            'PRODUCTS_API.login',
                            default=False,
                            )
        data = {
            'username': environ.get('PRODUCTS_API_USER'),
            'password': environ.get('PRODUCTS_API_PASSWORD')
        }
        headers = {
            'Content-Type': 'application/json'
        }
        response = requests.post(
            url,
            json=data,
            headers=headers
        )
        return response.json()

    @staticmethod
    def _overwrite_product_data(all_data):
        ProductsQuerySet.drop_collection()

        for product in all_data['data']['all_products']:
            ProductsQuerySet.save_record(product)
