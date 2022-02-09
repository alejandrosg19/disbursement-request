import logging
import traceback

from sentry_sdk import capture_message, configure_scope
from app.core.common.helpers import get_base_records
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
import json


class Service:
    @staticmethod
    def run(**kwargs):
        contact, _, _ = get_base_records(
            {'contactId': kwargs['disbursement'].contact_id})

        name = contact.get("name", "")
        email = contact.get("email", "")

        # bus data publication
        data_to_send = {
            "detail": {
                "params": {
                    "snipett": ("Es momento de "
                                "cumplir tus proyectos."
                                "Tu desembolso está listo."),
                    "slug": "desembolso-exitoso",
                    "email": "-1",
                    "data": {
                        "body": {
                            "nombre": name
                        }
                    },
                    "to": {
                        name: email
                    },
                    "appendToSubject": "¡Tu dinero va en camino!"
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
            error = 'Error when notifying approximation of payment date {}'.format(
                e)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                scope.set_extra('data send', str(data_to_send))
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
