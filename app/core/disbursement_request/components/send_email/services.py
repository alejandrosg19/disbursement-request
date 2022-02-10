# import json
# import logging
# import traceback
# from sentry_sdk import capture_message, configure_scope
# from app.core.common.infraestructure.event_bridge_service_provider import (
#     EventBridgeServiceProvider
# )


class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement', None)
        data_to_send = kwargs.get('data_to_send', {})
        canal = kwargs.get('information_delivery_channel', None)

        if not canal:
            Service.send_email(data_to_send)

        # TODO call methods that create data, depending on the channel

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

        print(data_to_send)

        # TODO validate bus source EventBridge
        # try:
        #     EventBridgeServiceProvider.put_events(
        #         source='comunications.aliatu.email.template',
        #         detailType='email_information',
        #         detail=json.dumps(data_to_send)
        #     )
        # except Exception as e:
        #     error = 'Error when notifying email {}'.format(
        #         e)
        #     print(error)
        #     with configure_scope() as scope:
        #         scope.set_extra('errors', str(error))
        #         scope.set_extra('backtrace', traceback.format_exc())
        #         scope.set_extra('data send', str(data_to_send))
        #         capture_message(e)
        #         logging.error(str(error))
        #     raise RuntimeError(error)
