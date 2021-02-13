from app.api.v1.middlewares import RequireJSON
from dotenv import load_dotenv
from os import environ

load_dotenv()

MIDDLEWARES = [
    RequireJSON()
]

MONGO = {
    'db': environ.get("MONGO_DATABASE"),
    'host': environ.get("MONGO_HOST"),
    'port': int(environ.get("MONGO_PORT")),
    'username': environ.get("MONGO_USER"),
    'password': environ.get("MONGO_PASS")
}

REDIS = {
    'host': environ.get("REDIS_HOST"),
    'port': int(environ.get("REDIS_PORT")),
    'password': environ.get("REDIS_PASS")
}


def mysql_connection():
    user = environ.get('MYSQL_DATABASE_USER')
    password = environ.get('MYSQL_DATABASE_PASSWORD')
    name = environ.get('MYSQL_DATABASE_DB')
    host = environ.get('MYSQL_DATABASE_HOST')
    port = environ.get('MYSQL_DATABASE_PORT')
    return "mysql+pymysql://{}:{}@{}:{}/{}".format(user, password, host, port,
                                                   name)
