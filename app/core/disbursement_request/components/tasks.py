from config.celery import celery_app
from app.core.disbursement_request.helpers import BuildNotifiactionInformation
from app.core.disbursement_request.components import (
    EmailService, SmsService, WebHookService, NotifyService,
    NotifyBilling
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
    EmailService.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_credit_line_created(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    disbursement = kwargs.get('disbursement', None)
    data = BuildNotifiactionInformation.email_credit_line_created(
        **kwargs)
    EmailService.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_successful_purchases(**kwargs):
    """[Waldos]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    disbursement = kwargs.get('disbursement', None)
    data = BuildNotifiactionInformation.email_successful_purchases(
        kwargs)
    EmailService.run(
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
    EmailService.run(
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
    EmailService.run(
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
    data = BuildNotifiactionInformation.email_partial_refund(
        **kwargs)

    disbursement = kwargs.get('disbursement', None)
    EmailService.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_full_refund(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.email_full_refund(
        **kwargs)

    disbursement = kwargs.get('disbursement', None)
    SmsService.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def sms_successful_purchase(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.sms_successful_purchase(
        **kwargs)

    disbursement = kwargs.get('disbursement', None)
    SmsService.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def sms_full_refund(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.sms_full_refund(
        **kwargs)

    disbursement = kwargs.get('disbursement', None)
    SmsService.run(
        disbursement=disbursement,
        data_to_send=data,
    )


@celery_app.task()
def email_quota_increase_approved(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.email_quota_increase_approved(
        **kwargs)

    EmailService.run(
        data_to_send=data,
    )


@celery_app.task()
def webhook_credit_line_creation(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data_to_send = BuildNotifiactionInformation.webhook_credit_line_creation(
        **kwargs)
    WebHookService.run(
        data_to_send=data_to_send,
    )
    return {}


@celery_app.task()
def webhook_disbursement_state(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.webhook_disbursement_state(
        **kwargs)

    WebHookService.run(
        data_to_send=data,
    )
    return {}


@celery_app.task()
def success_payment_credit_line(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.success_payment_credit_line(
        **kwargs)

    EmailService.run(
        data_to_send=data,
    )
    return {}


@celery_app.task()
def alert_profile_credit_create(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    data = BuildNotifiactionInformation.alert_profile_credit_create(
        **kwargs)

    NotifyService.run(data)
    return {}


@celery_app.task()
def billing_payment(**kwargs):
    """[summary]
        kwargs: {
            "disbursement" : dict
            "extra_information": dict

        }
    """
    disbursement = kwargs.get('disbursement', None)
    data = BuildNotifiactionInformation.billing_payment(
        **kwargs)
    NotifyBilling.run(
        disbursement=disbursement,
        data_to_send=data,
    )
