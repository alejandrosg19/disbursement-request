# Write all the messages and then return the assigned response

def message_handler(msg):
    messages = {
        # Error handler serializer
        'MSG_REGEX': '.*?[@]',
        'MSG_AMOUNT_NOT_PAID': 'Amount not paid, due',
        'MSG_TEST_MAIL': 'test@example.com',
        'MSG_CONTACT_EMAIL': 'Contact email',
        'MSG_TEST_DATE': '2021-10-06 18:21:09',
        'MSG_DISBURSEMENT_IDENTIFIER': 'Disbursement identifier',
        'MSG_DISBURSEMENT_UUID_IDENTIFIER': 'Disbursement uuid identifier',
        'MSG_DISBURSEMENT_START_DATE': 'Disbursement start date',
        'MSG_AMOUNT_REQUEST': 'Amount request',
        'MSG_TYPE_REQUEST': 'Type of request',
        'MSG_UNIQUE_IDENTIFIER_APP': 'Unique identifier of the application',
        'MSG_STATE_PROCESS': 'State of the process',
        'MSG_STATE_CODE': 'State code',
        # Error handler products/opt/process
        'MSG_WALDOS_PAY': 'Waldo’s Pay'
    }

    return messages[msg]
