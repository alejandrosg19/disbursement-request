from config.celery import celery_app
from app.core.disbursement_request.components.send_email.services import (
    Service
)


@celery_app.task()
def email_successful_purchase(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    pass


@celery_app.task()
def email_disbursement_in_process(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    disbursement = kwargs.get('disbursement', None)
    contact = kwargs.get('extra_information', {}).get('contact', {})
    product = kwargs.get('extra_information', {}).get('product', {})

    data = {
        "snipett": "Tu desembolso esta en proceso",
        'slug': "desembolso-proceso-alianza",
        'name': contact.get('name', ''),
        'email': contact.get('email', ''),
        'email_subject': 'tu desembolso esta en proceso',
        "data_to_send": {
            "nombre": contact.get('name', ''),
            "nombre_credito": product.get('name', ''),
            "monto_solicitado": disbursement.get('original_principal', ''),
            "nombre_alianza": product.get('product_type', '').get('name', '')
        }
    }

    Service.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_partial_refund(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    pass


@celery_app.task()
def email_full_refund(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    pass


@celery_app.task()
def sms_successful_purchase(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    pass


@celery_app.task()
def sms_partial_refund(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    pass


@celery_app.task()
def sms_full_refund(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    pass
