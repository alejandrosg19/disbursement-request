import falcon
import redis
import mongoengine as mongo

from sqlalchemy import create_engine
from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import sessionmaker
from falcon_multipart.middleware import MultipartMiddleware

from spectree import SpecTree
from config import settings
from config.openapi import PAGES
from config.openapi import PATH
from config.openapi import TITLE
from config.openapi import VERSION
from .celery import celery_app

Base = automap_base()
engine = create_engine(settings.mysql_connection(), pool_size=20, max_overflow=0)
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
    port=settings.MONGO['port']
)

redis = redis.Redis(
    host=settings.REDIS['host'],
    port=settings.REDIS['port'],
    password=settings.REDIS['password'],
)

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
