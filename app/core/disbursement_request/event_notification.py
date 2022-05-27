import json
import logging
import traceback
from os import environ
from app.core.common.utils import get_now
from app.core.common.helpers import get_base_records
from sentry_sdk import capture_message, configure_scope
from app.core.common.calculate_process import CalculateProcess
from app.core.disbursement_request.helpers import BuildNotifiactionInformation
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    CreditLinesQuerySet
)


class EventNotification:

    def notify_about_to_be_late_or_after(
            app: dict, quota: dict, date_configuration: dict):
        capture_message("notify_about_to_be_late_or_after")

        contact, product, _ = get_base_records(
            {'contactId': app['contact_id'], 'productId': app['product_id']})
        credit_line = CreditLinesQuerySet.find({'id': app['credit_line_id']})

        date = (date_configuration['date']
                if 'date' in date_configuration else get_now())
        calculations_config = ProductsQuerySet.get_calculation_config(product)
        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=app,
            specific_date=date
        )
        calculate_instance.process()

        array_date = date.split('-')
        amount_to_paid = (
            calculate_instance.to_pay_at_date().get('value', '')
            if calculate_instance else ''
        )

        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line.credit_request_id)

        name = contact.get("name", '')
        email = contact.get("email", '')

        message = {
            'dia_vencimiento': array_date[2],
            'mes_vencimiento': array_date[1],
            'ano_vencimiento': array_date[0],
            'valor_a_pagar': amount_to_paid,
            'nombre': name,
            "snipett": "Prográmate. Tu pago está próximo a vencer."

        }

        # bus data publication
        data_to_send = {
            "params": {
                "email": "aliatu-se-acerca-tu-fecha-de-pago",
                "data": message,
                "to": {
                    name: email
                }
            }
        }
        try:
            source = environ.get(
                'SOURCE_SEND_EMAIL',
                'comunications.aliatu.email.templates')
            EventBridgeServiceProvider.put_events(
                source=source,
                detail_type='Notification',
                detail=json.dumps(data_to_send)
            )
            capture_message("Final publicada info a: {}".format(email))
        except Exception as e:
            error = 'Error when notifying approximation of payment date {}'.format(
                e)
            with configure_scope() as scope:
                scope.set_extra('errors', str(error))
                scope.set_extra('backtrace', traceback.format_exc())
                scope.set_extra('data send', str(data_to_send))
                capture_message(e)
                logging.error(str(error))
