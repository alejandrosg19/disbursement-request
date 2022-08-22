import dotenv
dotenv.load_dotenv()
import os
import logging
from logging.handlers import RotatingFileHandler
import falcon
import redis
import mongoengine as mongo

from sqlalchemy import create_engine
from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import sessionmaker
from falcon_multipart.middleware import MultipartMiddleware

import sentry_sdk
from sentry_sdk.integrations.falcon import FalconIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
# from sentry_sdk.integrations.logging import LoggingIntegration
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

# sentry_logging = LoggingIntegration(
#     level=logging.DEBUG,
#     event_level=logging.DEBUG
# )

if os.environ.get('SENTRY_SDK_DNS'):
    sentry_sdk.init(
        environment=os.environ.get('APP_ENV'),
        dsn=os.environ.get('SENTRY_SDK_DNS'),
        integrations=[
            FalconIntegration(),
            CeleryIntegration(),
            RedisIntegration()
            # sentry_logging
        ],
    )
    sentry_sdk.utils.MAX_STRING_LENGTH = 2048


app = falcon.API(
    middleware=[MultipartMiddleware()]
)

# By default the documentation is shown in apidoc/redoc
# For some reason the key path from spectree doesnt work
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
    maxBytes=5 * 1024 * 1024,
    backupCount=1
)
file_handler.setFormatter(log_file_formatter)
file_handler.setLevel(level=logging.INFO)
logger.addHandler(file_handler)
