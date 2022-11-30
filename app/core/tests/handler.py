import datetime

payment_to_mongo = {
    'uuid': 'uuid_1',
    'payment_request_id': 1,
    'disbursement_id': 'disbursement_id_1',
    'date_at': datetime.datetime(2022, 3, 4),
    'original_amount': 100,
    'applied_amount': 50,
    'capital': 50,
    'total_charges': 0,
    'debt_left': '',
    'meta_charges': 'meta_charges_1',
    'meta_calculate': 'meta_calculate_1',
}

payment_to_mongo_two = {
    'uuid': 'uuid_2',
    'payment_request_id': 1,
    'disbursement_id': 'disbursement_id_1',
    'date_at': datetime.datetime(2022, 3, 4),
    'original_amount': 600,
    'applied_amount': 100,
    'capital': 500,
    'total_charges': 0,
    'debt_left': '',
    'meta_charges': 'meta_charges_1',
    'meta_calculate': 'meta_calculate_1',
}

payment_return_to_mongo = {
    "amount": 8000,
    "description": "description1",
    "payment_request_id": 1,
    "refundable": 0,
    "incoming_bank_id": 1,
    "outbound_bank_id": 2,
}

payment_return_to_mongo_two = {
    "amount": 3000,
    "description": "description2",
    "payment_request_id": 2,
    "refundable": 0,
}

data_payment_request = {
    "uuid": "uuid1",
    "credit_line_id": "credit_line_id1",
    "sign": "sign1",
    "date_to_calculate": datetime.datetime(2022, 11, 4, 0, 0),
    "freezed_on": datetime.datetime(2022, 11, 4, 0, 0),
    "amount": 1000.1,
    "reference": "reference1",
    "amount_applied": 1000.1,
    "disbursement_id": "disbursement_id1",
    "contact_id": "contact_id1",
    "payment_id": 1,
    "payment_method_id": 1,
    "user_id": 1,
    "is_debit": 1,
    "meta_request": "meta_request1",
    "meta_calculator": "meta_calculator1",
    "application_amount": "application_amount1",
    "is_calculated": 1
}
