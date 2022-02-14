from config.celery import celery_app
from app.core.disbursement_request.helpers import BuildNotifiactionInformation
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
    disbursement = kwargs.get('disbursement', None)
    data = BuildNotifiactionInformation.email_disbursement_in_process(
        kwargs)
    Service.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_failed_purchase(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.email_failed_purchase(
        kwargs)

    disbursement = kwargs.get('disbursement', None)
    Service.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_disbursement_in_process(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.email_disbursement_in_process(
        **kwargs)

    disbursement = kwargs.get('disbursement', None)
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
