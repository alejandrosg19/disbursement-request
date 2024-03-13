import os
from dotenv import load_dotenv
from os import environ


load_dotenv()


# DB
MONGO_URI = environ.get("MONGO_URI")
TIME_EXPIRE_TMP_DATA = 1 * 24 * 60 * 60
TIME_EXPIRE_TMP_DATA_CREDIT_LINES = 10 * 24 * 60 * 60
TIME_EXPIRE_STORE_PREVIUS_DATA = 30 * 24 * 60 * 60
REVERSE_PAYMENT_REFERENCE = (
    "payment_reference_{}_date_stored_{}")
REDIS = {
    'host': environ.get("REDIS_HOST"),
    'port': int(environ.get("REDIS_PORT")),
    'password': environ.get("REDIS_PASS"),
    'db': environ.get("REDIS_DB", 1)
}

AWS = {
    'aws_access_key_id': environ.get('AWS_ACCESS_KEY_ID'),
    'aws_secret_access_key': environ.get('AWS_SECRET_ACCESS_KEY'),
    'region_name': environ.get('AWS_REGION'),
    'payment_bucket': environ.get('AWS_PAYMENT_BUCKET'),
    'disbursement_bucket': environ.get('AWS_DISBURSEMENT_BUCKET'),
    'event_bus_name': environ.get('AWS_EVENT_BUS_NAME', "communications-test")
}


def mysql_connection() -> str:
    user = environ.get('MYSQL_DATABASE_USER')
    password = environ.get('MYSQL_DATABASE_PASSWORD')
    name = environ.get('MYSQL_DATABASE_DB')
    host = environ.get('MYSQL_DATABASE_HOST')
    port = environ.get('MYSQL_DATABASE_PORT')
    return "mysql+pymysql://{}:{}@{}:{}/{}".format(user, password, host, port,
                                                   name)


# Sources externals services
CALCULATOR_VERSION = environ.get("CALCULATOR_VERSION", "v1")
OBJECT_VERSION_TO_SEND = environ.get("OBJECT_VERSION_TO_SEND", 1)

SOURCES = {
    "CALCULATOR": {
        "amortization": '{}/api/{}/amortization'.format(
            environ.get('CALCULATOR_URL'),
            CALCULATOR_VERSION
        ),
        "payment_plan": '{}/api/v1/payment_plan'.format(
            environ.get('CALCULATOR_URL', None)
        )
    },
    "CALCULATOR_MOVISTAR": {
        'debt': '/api/v1/application/{}/debt'.format(
            'uid_application'
        ),
        'payment_plan_test': 'https://calculator.sg-movistarmoneyempresas.co/api/v1/payment-plan-simulation',
        "payment_plan": '/api/v1/payment-plan-simulation',
        "payment": '/api/v1/application/payment'
    },
    "PRODUCTS_API": {
        "get_products": '{}/client/graphql'.format(environ.get(
            'PRODUCTS_API_URL')),
        "login": '{}/login'.format(environ.get('PRODUCTS_API_URL'))
    },
    "OTP_API": {
        "get_code": '{}/api/v1/otp/{}/validate'.format(
            environ.get('OTP_SERVICE_URL'), "code_otp"),
        "update_code": '{}/api/v1/otp/{}/update'.format(
            environ.get('OTP_SERVICE_URL'), "code_otp")
    },
    "BANK_API": {
        "get_bank": '{}/api/v1/customer'.format(
            environ.get('SERVICE_BANK_ACCOUNT_URL')
        )
    },
    "MS_EXTRACT": {
        "store_extract": '{}/api/v1/extracts'.format(
            environ.get('MS_EXTRACTS_URL', None)
        )
    },
    "STP_SERVICE": {
        "get_stp": '{}/api/v1/account/'.format(
            environ.get('STP_SERVICE_URL', None)
        )
    },
    "DISPERSION_SERVICE": {
        "get_bank_origen": '{}/api/v1/companies/id_company/banks'.format(
            environ.get('DISPERSION_SERVICE_URL', None))
    },
    "TAGS_SERVICE": {
        "get_tags": '{}/api/v1/tags/references/credit_line/assigned'.format(
            environ.get('SOURCE_TAGS_SERVICE', None))
    }
}

# Reporter
NOTIFICACTION_TRANSACTION_CONFIG = {
    "DisbursementsModel": environ.get('EVENT_NOTIFICATIONS_DISBURSEMENTS', None),
    "ContactsModel": environ.get('EVENT_NOTIFICATIONS_CONTACTS', None),
    "CreditLinesModel": environ.get('EVENT_NOTIFICATIONS_CREDITLINES', None),
    "Payments": environ.get('EVENT_NOTIFICATIONS_PAYMENTS', None),
    "ReverseModel": environ.get('EVENT_NOTIFICATIONS_REVERSES', None),
    "ProductsModel": environ.get('EVENT_NOTIFICATIONS_PRODUCTS', None),
    "PrepaidsModel": environ.get('EVENT_NOTIFICATIONS_PREPAID', None),
    "CreditRequestModel": environ.get('EVENT_NOTIFICATIONS_CREDIT_REQUEST', None)
}

# Components
DISBURSEMENTS_COMPONENTS = "app.core.disbursement_request.components"\
    ".{}.services"
PAYMENT_DRIVER_LOCATION = "app.core.payments.payment_drivers"
DISBURSEMENTS_COMPONENTS_TASKS = "app.core.disbursement_request.components"\
    ".handler"
# Locals Files
FILE_RULES = "{}{}".format(
    os.getcwd(),
    '/app/core/common/infraestructure/rules.json'
)

TEMPLATES = {
    # TEMPLATES
    'plan_pagos_aliatu': 'plan_pagos_aliatu.html',
    'other_pages_plan_pagos_aliatu': 'other_pages_plan_pagos_aliatu.html',
    'plan_pagos_plurall': 'plan_pagos_plurall.html',
    'other_pages_plan_pagos_plurall': 'other_pages_plan_pagos_plurall.html',

    # NAME PDF EMAIL
    'pdf_name_aliatu': {
        'name': 'plan_pagos'
    },
    'pdf_name_plurall': {
        'name': 'plan_pagos'
    },

    # FOOTER
    'footer_aliatu': {
        "file": 'footer_aliatu.png',
        "coordinates": (52, 0, 520, 95),
    },
    'footer_plurall': {
        "file": 'footer_plurall.png',
        "coordinates": (60, 10, 460, 95),
    },

    # CONF PAGES
    'pages_aliatu': {
        "items_principal_page": 12,
        "items_per_page": 12
    },
    'pages_plurall': {
        "items_principal_page": 12,
        "items_per_page": 12
    },
}

STORAGE_FOLDER = "{}{}".format(
    os.getcwd(),
    '/app/core/storage'
)

TEMPLATES_FOLDER = "app.core.common.render_template"
TEMPLATE_FOLDER_PATH = "{}{}".format(
    os.getcwd(),
    '/app/core/common/templates'
)

PERIODICITY = {
    'month': {
        'days': 30
    }
}
FILE_LOGS = "tmp.log"
SCOPES_ALLOWED = ['prepaid', 'configuration']

DISBURSEMENT_STATES_TO_CONSULT_CALCULATOR = ['request-disbursed']

STATES_TO_VALIDATE_IN_REDIS = ["request-init", "request-ready-to-disburse",
                               "request-disbursed", "request-rejected", "request-paid"]

STATES_TO_VALIDATE_IN_REDIS_FOR_PAYMENTS = ["request-disbursed"]

KEYS_NOT_SAVED_REDIS = ["logCalSentry", "checkStatesInCal", "validateRedis"]

PARAMS_PAGINATOR = ['perPage', 'pageNumber', 'orderBy']

MAXIMUM_NUMBER_OF_DISBURSEMENTS = int(environ.get(
    'MAXIMUM_NUMBER_OF_DISBURSEMENTS', 5))

PRODUCTS_TO_NOTIFY = [
    "aliatu-cuota-variable-estandar"
]

TOLERANCE_VALUES = {
    'applicationTolerance': environ.get(
        'APPLICATION_TOLERANCE_VALUE', 5),

    'balanceTolerance': environ.get('BALANCE_TOLERANCE_VALUE', 5),

    'loanForgiveTolerance': environ.get(
        'LOAN_FORGIVE_TOLERANCE_VALUE', 5),
    'minValueReturn': environ.get("MIN_VALUE_TO_RETURN", 5)
}

START_AND_END_TIME = {
    'inicialTime': '00:00:00',
    'endTime': '23:59:59'
}
CALCULATOR_VERSION_PATH = "version_calculator.name"
CALCULATOR_VERSION_HOST = "version_calculator.url"

PAYMENTS_INBOUND_QUEUE = environ.get('PAYMENTS_INBOUND_QUEUE')
CREDIT_LINE_CREATION_QUEUE = environ.get('CREDIT_LINE_CREATION_QUEUE')
ORDER_OF_AMORTIZATION = {
    "calculator_default": ["last_quota", "value", "total"],
    "calculator_v2": ["total_late_quota", "total_quota", "total_credit"]
}
DESCRIPTION_PAYMENT_RETURN = "Credit balance - System"
PRODUCT_CONFIG_VALUES = ["host_url", "api_key"]
REDIS_OTP_KEY = 'otp_code_'
REDIS_TIME_OUT_REVERSE = environ.get('REDIS_TIME_OUT_REVERSE', 300)
NAME_PRODUCT_ORDINARY = "ordinario"
PATH_CONSTANTS_CREDIT_REQUEST = "product_config.calculator_config.calculator_values.constants"
NUMBER_THREADS_FOR_MULTITASKING = 16

AMORTIATION_TYPE = {
    "calculator_v2": ["reduce_quota", "reduce_time", "reduce_debt"]
}

EXPRESSIONS_OPERATIONS_IN_DB_NOT_ALLOWED = {
    'mysql': r'\b(UPDATE|DELETE|INSERT|ALTER|DROP)\b'
}
EXPRESSIONS_OPERATIONS_IN_DB_ALLOWED = {
    'mysql': r'\bSELECT\b'
}
DETAIL_NOTIFY_TRANSACTION = {
    'default': 'Notification',
    'line_paid': 'credit-line.paid',
    'line_deleted': 'credit-line.deleted'
}
SOURCE_ALLOWED_TO_DELETE = ['plurall']
DEFAULT_FIELDS_TO_DELETE = {
    "endpoint_debt": [
        "disbursements.disbursement.calculator_config",
        "disbursements.disbursement.contact_bank",
        "disbursements.disbursement.contact_forms",
        "disbursements.paymentPlan"
    ],
    "endpoint_all_info": [
        "disbursements.calculator_config",
        "disbursements.contact_bank",
        "disbursements.contact_forms"
    ]
}
KEYS_TO_OMIT_IN_CREDIT_LINE = ['id', 'contact_id', 'product_id', 'payment_day']
