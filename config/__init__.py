import logging
import os
from logging.handlers import RotatingFileHandler
import falcon
import redis
import mongoengine as mongo
import socket
from sqlalchemy import create_engine
from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import sessionmaker
from falcon_multipart.middleware import MultipartMiddleware

import sentry_sdk
from sentry_sdk.integrations.falcon import FalconIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.redis import RedisIntegration


from spectree import SpecTree
from config import settings
from config.openapi import TITLE
from config.openapi import VERSION
Base = automap_base()
engine = create_engine(settings.mysql_connection(),
                       pool_size=60, max_overflow=20, pool_recycle=3600)
Session = sessionmaker(bind=engine)


"""
Initialize MongoDB
"""
# DB, the connect flag is because it is getting a warning in the
# celery beat process
mongo.connect(host=settings.MONGO_URI, connect=False)

redis = redis.Redis(
    host=settings.REDIS['host'],
    port=settings.REDIS['port'],
    password=settings.REDIS['password'],
    db=settings.REDIS['db'],
)


def before_send(event, hint):
    if event.get('level', None) == 'info':
        return None

    event['extra']['env_reference'] = socket.gethostname()
    if 'exc_info' in hint:
        exc_type, _, _ = hint['exc_info']
        error_types_to_ignore = [
            'PaymentRequestNotFound',
            'CalculatorError',
            'CreditLineNotFound',
            'TemplateNotFound',
            'OperationalError',
            "QueueDoesNotExist"
        ]
        if exc_type.__name__ in error_types_to_ignore:
            return None
    return event


if os.environ.get('SENTRY_SDK_DNS'):
    sentry_sdk.init(
        environment=os.environ.get('APP_ENV'),
        dsn=os.environ.get('SENTRY_SDK_DNS'),
        before_send=before_send,
        integrations=[
            FalconIntegration(),
            CeleryIntegration(),
            RedisIntegration()
        ],
    )
    sentry_sdk.utils.MAX_STRING_LENGTH = 2048

app = falcon.API(
    middleware=[MultipartMiddleware()]
)

api = SpecTree(
    'falcon',
    title=TITLE,
    version=VERSION
)

# create logger
logger = logging.getLogger("Disbursements")
logger.setLevel(level=logging.DEBUG)

# set formatter
log_file_formatter = logging.Formatter(
    "%(asctime)s;%(levelname)s;%(message)s",
    "%Y-%m-%d %H:%M:%S")

file_handler = RotatingFileHandler(
    filename=settings.FILE_LOGS,
    maxBytes=1024 * 1024 * 10,
    mode="a",
    backupCount=5,
    delay=True
)
file_handler.setFormatter(log_file_formatter)
file_handler.setLevel(level=logging.INFO)
logger.addHandler(file_handler)
