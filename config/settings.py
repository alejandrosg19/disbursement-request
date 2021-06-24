import os
from dotenv import load_dotenv
from os import environ
from app.api.v1.middlewares import RequireJSON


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

AWS = {
    'aws_access_key_id': environ.get('AWS_ACCESS_KEY_ID'),
    'aws_secret_access_key': environ.get('AWS_SECRET_ACCESS_KEY'),
    'region_name': environ.get('AWS_REGION'),
    'payment_bucket': environ.get('AWS_PAYMENT_BUCKET'),
    'disbursement_bucket': environ.get('AWS_DISBURSEMENT_BUCKET')
}


def mysql_connection():
    user = environ.get('MYSQL_DATABASE_USER')
    password = environ.get('MYSQL_DATABASE_PASSWORD')
    name = environ.get('MYSQL_DATABASE_DB')
    host = environ.get('MYSQL_DATABASE_HOST')
    port = environ.get('MYSQL_DATABASE_PORT')
    return "mysql+pymysql://{}:{}@{}:{}/{}".format(user, password, host, port,
                                                   name)


def mysql_connection_general():
    user = environ.get('GENERAL_DB_USERNAME')
    password = environ.get('GENERAL_DB_PASSWORD')
    name = environ.get('GENERAL_DB_DATABASE')
    host = environ.get('GENERAL_DB_HOST')
    port = environ.get('GENERAL_DB_PORT')
    return "mysql+pymysql://{}:{}@{}:{}/{}".format(user, password, host, port,
                                                   name)


# Sources externals services
SOURCES = {
    "CALCULATOR": {
        "amortization": '{}/api/v1/amortization'.format(
            environ.get('CALCULATOR_URL'))
    },
    "PRODUCTS_API": {
        "get_products": '{}/client/graphql'.format(environ.get(
            'PRODUCTS_API_URL')),
        "login": '{}/login'.format(environ.get('PRODUCTS_API_URL'))
    }
}

# Components
DISBURSEMENTS_COMPONENTS = "app.core.disbursement_request.components"\
    ".{}.services"
PAYMENT_DRIVER_LOCATION = "app.core.payments.payment_drivers"

# Locals Files
FILE_RULES = "{}{}".format(
    os.getcwd(),
    '/app/core/common/infraestructure/rules.json'
)
STORAGE_FOLDER = "{}{}".format(
    os.getcwd(),
    '/app/core/storage'
)

SERIALIZER_RESPONSE = "{}{}".format(
    os.getcwd(),
    '/app/api/v1/serializerResponse.json'
)

PERIODICITY = {
    'month': {
        'days': 30
    }
}

SCOPES_ALLOWED = ['prepaid', 'configuration']

TOLERANCE_VALUES = {
    'applicationTolerance': environ.get(
        'APPLICATION_TOLERANCE_VALUE', 100),

    'balanceTolerance': environ.get('BALANCE_TOLERANCE_VALUE', 100),

    'loanForgiveTolerance': environ.get(
        'LOAN_FORGIVE_TOLERANCE_VALUE', 3000),
    'minValueReturn': environ.get("MIN_VALUE_TO_RETURN", 3000)
}

PAYMENTS_INBOUND_QUEUE = environ.get('PAYMENTS_INBOUND_QUEUE')
CREDIT_lINE_CREATION_QUEUE = environ.get('CREDIT_lINE_CREATION_QUEUE')
ORDER_OF_AMORTIZATION = ["last_quota", "value", "total"]
DESCRIPTION_PAYMENT_RETURN = "Credit balance - System"
