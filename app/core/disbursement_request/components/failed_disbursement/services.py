import logging
import traceback
import json
from unicodedata import name

from app.core.common.helpers import get_base_records
from sentry_sdk import capture_message, configure_scope
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider)


class Service:
    @staticmethod
    def run(**kwargs):

        contact, _, _ = get_base_records(
            {'contactId': kwargs['disbursement'].contact_id})

        name = contact.get("name", "")
        email = contact.get("email", "")

        data_to_send = {
            "detail": {
                "params": {
                    "snipett": "El banco ha rechazado tu desembolso",
                    "slug": "desembolso-fallido-alianza",
                    "email": "-1",
                    "data": {
                        "body": {
                            "nombre": name
                        }
                    },
                    "to": {
                        name: email
                    },
                    "appendToSubject": "Ha surgido un problema con tu desembolso"
                }
            }
        }
        try:
            # TODO SEND payment plan
            EventBridgeServiceProvider.put_events(
                source='comunications.aliatu.email.template',
                detailType='email_information',
                detail=json.dumps(data_to_send)
            )
        except Exception as e:
            error = 'Error when notifying approximation of payment date {}'.format(
                e)
            print(error)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                scope.set_extra('data send', str(data_to_send))
                capture_message(e)
                logging.error(str(error))
            raise RuntimeError(error)
