from app.core.common.utils import get_now
from app.core.common.helpers import get_base_records
from app.core.common.calculate_process import CalculateProcess
from app.core.common.infraestructure.queryset import ProductsQuerySet


class EventNotification:

    def notifyAboutToBeLateOrLate(app: dict, quota: dict,
                                  date_configuration: dict):

        contact, product, _ = get_base_records({'contactId': app['contact_id'],
                                                'productId': app['product_id']})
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

        message = {
            'product_id': product.uuid,
            'payment_date': date,
            'state_of_application': date_configuration['type'],
            'days_of_difference': date_configuration['days'],
            'customer': {
                'dni_type': (contact['document_type']
                             if contact['document_type'] else ''),
                'dni': (contact['document'] if contact['document'] else ''),
            },
            'debt': {
                'today_to_pay': (calculate_instance.to_pay_at_date()
                                 if calculate_instance else '')
            },
            'application': {
                'uuid': app['uuid'],
                'start_date': app['plan_start_date'],
                'due_date': app.get('plan_finish_date', ''),
                'principal': app['principal']
            }
        }

        print(message)

        # TODO carry out the response process and send data via sns bus
