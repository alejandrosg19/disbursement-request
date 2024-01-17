from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv
from os import environ
from config.settings import REDIS

load_dotenv()

celery_app = Celery(
    'config',
    broker=f"redis://{REDIS['host']}:{REDIS['port']}/0",
    include=[
        'app.core.common.tasks',
        'app.core.payments.tasks',
        'app.core.credit_line.tasks',
        'app.core.disbursement_request.cron_task',
        'app.core.disbursement_request.tasks',
        'app.core.scripts.poorly_amortized_disbursements'
    ]
)
TIME_TO_CHECK_UNPROCESSED_PAYMENTS = environ.get(
    'TIME_TO_CHECK_UNPROCESSED_PAYMENTS', 1)

celery_app.conf.timezone = environ.get('TIMEZONE')
celery_app.conf.enable_utc = True


@celery_app.task(bind=True)
def debug_task(self):
    print('Request: {0!r}'.format(self.request))


celery_app.conf.beat_schedule = {
    'check-incoming-payments': {
        'task': 'app.core.payments.tasks.listen_incoming_payments',
        'schedule': crontab()
    },
    'check-unprocessed-payments': {
        'task': 'app.core.payments.tasks.check_unprocessed_payments',
        'options': {
            'queue': 'payments-queue'
        },
        'schedule': crontab(minute='*/{}'.format(TIME_TO_CHECK_UNPROCESSED_PAYMENTS))
    },
    'check-late-quotas': {
        'task': 'app.core.disbursement_request.tasks.check_late_quotas',
        'schedule': crontab(hour=0, minute=10)
    },
    'update-days-lates': {
        'task': 'app.core.disbursement_request.tasks.update_days_lates',
        'schedule': crontab(hour=0, minute=20)
    },
    'check-incoming-credit-line-creation': {
        'task': 'app.core.credit_line.tasks.listen_incoming_create_credit_line',
        'schedule': crontab()
    },
    'notify_disbursements_in_arrears': {
        'task': 'app.core.disbursement_request.tasks.notify_disbursements_in_arrears',
        'schedule': crontab(hour=1, minute=0)
    },
    'verify_notify_disbursements_in_arrears': {
        'task': 'app.core.disbursement_request.tasks.verify_notify_disbursements_in_arrears',
        'schedule': crontab(minute='*/10')
    },
    'check-notify-applications-close-to-late-or-after': {
        'task': 'app.core.disbursement_request.cron_task'
        '.check_notify_applications_close_to_late_or_after',
        'schedule': crontab(hour=2, minute=0)
    },
    'delete_disbursements_and_prepaids_simulated': {
        'task': 'app.core.disbursement_request.tasks'
        '.delete_disbursements_and_prepaids_simulated',
        'schedule': crontab(minute='*/120')
    },
    # 'generate-extracts-by-product': {
    #     'task': 'app.core.disbursement_request.tasks.generate_extract_information_by_product',
    #     'schedule': crontab(minute='*/120')
    # },
    'generate-extracts-by-client': {
        'task': 'app.core.disbursement_request.tasks.generate_extract_information_by_client',
        'schedule': crontab(minute='*/920')
    },
    'storage_of_lines_with_many_disbursements': {
        'task': 'app.core.disbursement_request.tasks.storage_of_lines_with_many_disbursements',
        'schedule': crontab(hour=0, minute=30)
    },
    'notification_panel': {
        'task': 'app.core.disbursement_request.tasks.send_notify_users',
        'schedule': crontab(hour=0, minute=55)
    },
    'atomatic_payments_waldos': {
        'task': 'app.core.disbursement_request.tasks.atomatic_payments_waldos',
        'schedule': crontab(minute='*/120')
    },
    'release_capital_after_payment': {
        'task': 'app.core.payments.tasks.release_capital_after_payment',
        'schedule': crontab()
    },
    'validate_lines_blocked': {
        'task': 'app.core.credit_line.tasks.validate_lines_blocked',
        'schedule': crontab(hour=1, minute=0)
    }
}
