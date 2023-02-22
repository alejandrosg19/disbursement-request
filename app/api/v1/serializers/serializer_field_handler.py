# Write all the fields and then return the assigned response
from pydantic import Field

from app.api.v1.messages_handler import message_handler


def field_handler(field: str, req: str = None) -> Field:
    fields = {
        # Disbursement
        'DISBURSEMENT_UID': Field(
            req,
            example="101008982",
            description=message_handler('DISBURSEMENT_IDENTIFIER')),
        'DISBURSEMENT_UUID': Field(
            req,
            example="53c63eb6-d6b2-48e1-aa29-3c2b914d3215",
            description=message_handler('DISBURSEMENT_UUID')),
        'PERIODS':  Field(
            req,
            example=2,
            description=message_handler('AMOUNT_QUOTAS')),
        'PRINCIPAL': Field(
            req,
            example=500000,
            description=message_handler('TOTAL_DISBURSEMENT_VALUE')),
        'START_DATE':  Field(
            req,
            example=message_handler('TEST_DATE'),
            description=message_handler('DISBURSEMENT_START_DATE')),

        # Credit Line
        'CREDIT_LINE_UID': Field(
            req,
            example="101499194971",
            description="Credit line identifier"),
        'AMOUNT': Field(
            req,
            example=200.000,
            description=message_handler('AMOUNT_REQUEST')),
        'TYPE_REQUEST': Field(
            req,
            example="increase",
            description=message_handler('TYPE_REQUEST')),

        # Contact
        'CONTACT_DOCUMENT': Field(
            req,
            example=message_handler('DOCUMENT'),
            description=message_handler('CONTACT_IDENTIFIER_NUMBER')),
        'CONTACT_NAME': Field(
            req,
            example=message_handler('TEST_NAME'),
            description="Contact name"),
        'CUSTOMER_NAME':  Field(
            req,
            example=message_handler('TEST_NAME'),
            description="Customer name"),
        'FIRST_NAME': Field(
            req,
            example="Juan",
            description="Contact first name"),
        'EMAIL': Field(
            req,
            example=message_handler('TEST_MAIL'),
            description=message_handler('CONTACT_EMAIL')),
        'EMAIL_REGEX': Field(
            req,
            example=message_handler('TEST_MAIL'),
            description=message_handler('CONTACT_EMAIL'),
            regex=message_handler('REGEX')),

        # Pagination
        'PAGE_NUMBER': Field(
            req,
            example=1,
            description=message_handler('SEARCH_PAGE_NUMBER')),
        'PER_PAGE': Field(
            req,
            example=1,
            description=message_handler('AMOUNT_PER_PAGE')),

        # Shared or General
        'BALANCE': Field(
            req,
            example=0.0,
            description=message_handler('AMOUNT_NOT_PAID')),
        'STATUS': Field(
            req,
            example='approved',
            description=message_handler('STATE_PROCESS')),
        'GENERAL_UUID': Field(
            req,
            example=["53c63eb6-d6b2-67e1-aa29-3c2b914d3215"],
            description=message_handler('GENERAL_UUID')),
        'SUCCESS': Field(
            req,
            example='Success',
            description=message_handler('STATE_PROCESS')),

        # Update Credit Request
        'UPDATE_CREDIT_REQUEST_UID': Field(
            req,
            example="101008982",
            description=message_handler('UPDATE_CREDIT_REQUEST_IDENTIFIER')),

        'UPDATE_REQUEST_ID_MONGO': Field(
            req,
            example="101008982",
            description=message_handler('REQUEST_UPDATE_IDENTIFIER_MONGO')),

        # General
        'MESSAGE_SUCCESS': Field(
            req,
            example="Success",
            description=message_handler('SUCCESS')),

    }

    return fields[field]
