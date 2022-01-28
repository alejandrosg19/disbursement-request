from config.celery import celery_app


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
