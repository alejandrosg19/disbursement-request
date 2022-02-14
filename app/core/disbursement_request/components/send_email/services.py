import json
import logging
import traceback
from sentry_sdk import capture_message, configure_scope
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.utils import format_mongo_object
from app.core.common.helpers import get_base_records

from app.core.disbursement_request.helpers import BuildNotifiactionInformation


class Service:
    @staticmethod
    def run(**kwargs):
        """[summary]

        Returns:
            [params]: ['email_successful_purchase'...]
            params are loaded ONLY when executed from a transition
        """
        disbursement = kwargs.get('disbursement', {})
        params = kwargs.get('params', [])
        data_to_send = kwargs.get('data_to_send', {})

        # executed from task
        if not params and data_to_send:
            Service.send_email(data_to_send)

        # executed from transition
        elif params and "__iter__" in dir(params):
            disbursement = (
                disbursement
                if isinstance(disbursement, dict)
                else format_mongo_object(disbursement))

            contact, product, _ = get_base_records({
                'contactId': disbursement.get("contact_id", {}),
                'productId': disbursement.get("product_id", {})
            })
            extra_information = {
                "contact": contact,
                "product": product
            }
            for component_to_execute in params:
                module = getattr(BuildNotifiactionInformation,
                                 component_to_execute, None)
                if module:
                    data_to_send = module(
                        disbursement=disbursement,
                        extra_information=extra_information
                    )
                    Service.send_email(data_to_send)

        return disbursement

    @staticmethod
    def send_email(data: dict):
        name = data.get('name', '')
        email = data.get('email', '')

        data_to_send = {
            "detail": {
                "params": {
                    "snipett": data.get('snipett', ''),
                    "slug": data.get('slug', ''),
                    "email": "-1",
                    "data": data.get('data_to_send', {}),
                    "to": {
                        name: email
                    },
                    "appendToSubject": data.get('email_subject', ''),
                }
            }
        }

        try:
            EventBridgeServiceProvider.put_events(
                source='comunications.aliatu.email.template',
                detailType='email_information',
                detail=json.dumps(data_to_send)
            )
        except Exception as e:
            error = 'Error when notifying email {}'.format(
                e)
            print(error)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                scope.set_extra('data send', str(data_to_send))
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
