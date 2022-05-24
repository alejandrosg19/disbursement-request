import json
import logging
from os import environ
import traceback
from app.core.common.helpers import get_base_records
from app.core.common.utils import format_mongo_object
from sentry_sdk import capture_message, configure_scope
from app.core.disbursement_request.helpers import BuildNotifiactionInformation
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)


class Service:
    @staticmethod
    def run(**kwargs):
        """[summary]

        Returns:
            [params]: ['email successful_purchase'...]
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
                    try:
                        data_to_send = module(
                            disbursement=disbursement,
                            extra_information=extra_information
                        )
                        Service.send_email(data_to_send)
                    except Exception as e:
                        error = "{}{}".format(
                            "Error getting information from mail delivery module",
                            e)
                        with configure_scope() as scope:
                            scope.set_extra('errors', str(error))
                            scope.set_extra(
                                'backtrace', traceback.format_exc())
                            capture_message(e)
                            logging.error(str(error))

        return disbursement

    @staticmethod
    def send_email(data: dict):
        name = data.get('name', '')
        email = data.get('email', '')

        data_to_send = {
            "params": {
                "email": data.get('slug', ''),
                "data": data.get('data_to_send', {}),
                "to": {
                    name: email
                }
            }
        }
        email_subject = data.get('email_subject', None)
        file_base64 = data.get("data_to_send", {}).pop('file_base64', None)
        file_name = data.get("data_to_send", {}).pop('file_name', None)

        if email_subject:
            data_to_send["params"]["appendToSubject"] = email_subject

        if file_base64 and file_name:
            data_to_send["file"] = file_base64.decode("utf-8")
            data_to_send["filename"] = file_name
        try:
            capture_message(f" Enviado emaail a {email}")
            source = environ.get(
                'SOURCE_SEND_EMAIL',
                'comunications.aliatu.email.templates')

            EventBridgeServiceProvider.put_events(
                source=source,
                detail_type='Notification',
                detail=json.dumps(data_to_send)
            )
            capture_message(f" Correo enviado   {email}")
        except Exception as e:
            error = 'Error when notifying email {}'.format(
                e)

            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                scope.set_extra('data send', str(data_to_send))
                capture_message(e)
                logging.error(str(error))
