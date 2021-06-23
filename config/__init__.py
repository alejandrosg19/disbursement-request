import os
import falcon
import redis
import logging
import mongoengine as mongo

from sqlalchemy import create_engine
from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import sessionmaker
from falcon_multipart.middleware import MultipartMiddleware

import sentry_sdk
from sentry_sdk.integrations.falcon import FalconIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.redis import RedisIntegration

from spectree import SpecTree
from config import settings
from config.openapi import PAGES
from config.openapi import PATH
from config.openapi import TITLE
from config.openapi import VERSION

Base = automap_base()
engine = create_engine(settings.mysql_connection(),
                       pool_size=20, max_overflow=0)
Session = sessionmaker(bind=engine)

engine_general = create_engine(settings.mysql_connection_general())
SessionGeneral = sessionmaker(bind=engine_general)

"""
Initialize MongoDB
"""
mongo.connect(
    db=settings.MONGO['db'],
    username=settings.MONGO['username'],
    password=settings.MONGO['password'],
    host=settings.MONGO['host'],
    port=settings.MONGO['port'],
    connect=False
)

redis = redis.Redis(
    host=settings.REDIS['host'],
    port=settings.REDIS['port'],
    password=settings.REDIS['password'],
)

sentry_logging = LoggingIntegration(
    level=logging.DEBUG,
    event_level=logging.DEBUG
)

if os.environ.get('SENTRY_SDK_DNS'):
    sentry_sdk.init(
        dsn=os.environ.get('SENTRY_SDK_DNS'),
        integrations=[
            FalconIntegration(),
            CeleryIntegration(),
            RedisIntegration(),
            sentry_logging
        ],
    )
    sentry_sdk.utils.MAX_STRING_LENGTH = 2048


app = falcon.API(
    middleware=[MultipartMiddleware()]
)

api = SpecTree(
    'falcon',
    title=TITLE,
    version=VERSION,
    path=PATH,
    page=PAGES["swagger"]
)

from app.api.v1 import urls
