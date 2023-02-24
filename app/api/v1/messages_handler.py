# Write all the messages and then return the assigned response

def message_handler(msg: str) -> str:
    messages = {
        # Error handler serializer
        'REGEX': '.*?[@]',
        'TEST_MAIL': 'test@example.com',
        'TEST_NAME': 'Juan Perez',
        'DOCUMENT': '1234567',
        'CONTACT_EMAIL': 'Contact email',
        'CONTACT_IDENTIFIER_NUMBER': 'Contact identification number',
        'TEST_FULL_DATE': '2022-10-08 18:21:09',
        'TEST_DATE': '2022-10-08',
        'DISBURSEMENT_IDENTIFIER': 'Disbursement identifier',
        'DISBURSEMENT_UUID': 'Disbursement uuid identifier',
        'GENERAL_UUID': 'General uuid identifier',
        'DISBURSEMENT_START_DATE': 'Disbursement payment plan start date',
        'AMOUNT_REQUEST': 'Amount request',
        'AMOUNT_QUOTAS': 'Amount of quotas',
        'AMOUNT_NOT_PAID': 'Amount not paid, due',
        'AMOUNT_PER_PAGE': 'Amount per page',
        'ACTIVE_CREDIT_LINE_STATUS': 'Active credit line status',
        'TYPE_REQUEST': 'Type of request',
        'UNIQUE_IDENTIFIER_APP': 'Unique identifier of the application',
        'STATE_PROCESS': 'State of the process',
        'STATE_CODE': 'State code',
        'STATE_FILTER': 'States to filter by',
        'SUCCESS': 'Message success',
        'SEARCH_PAGE_NUMBER': 'Search page number',
        'TOTAL_DISBURSEMENT_VALUE': 'Total disbursement value',
        'PRODUCT_TRANSITIONS': 'Product transitions actions',
        # Error handler products/opt/process
        'MSG_WALDOS_PAY': 'Waldo’s Pay',
        'CREDIT_REQUEST_CODE': 'Credit request code identifier',
        'UPDATE_CREDIT_REQUEST_IDENTIFIER': 'General uid identifier for update requests',
        'REQUEST_UPDATE_IDENTIFIER_MONGO': 'Request update identifier mongo'
    }

    return messages[msg]
