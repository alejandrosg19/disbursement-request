from celery import Celery
from dotenv import load_dotenv
from os import environ
from config.settings import REDIS

load_dotenv()

celery_app = Celery(
    'tasks',
    broker=f"redis://{REDIS['host']}:{REDIS['port']}/0",
    backend=f"redis://{REDIS['host']}:{REDIS['port']}/1",
    include=['app.core.common.tasks']
)

celery_app.conf.timezone = environ.get('TIMEZONE')
celery_app.conf.enable_utc = True

@celery_app.task(bind=True)
def debug_task(self):
    print('Request: {0!r}'.format(self.request))
