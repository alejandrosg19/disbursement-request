from celery import Celery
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

}
