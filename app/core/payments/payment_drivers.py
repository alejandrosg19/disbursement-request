import hashlib
import json

class PaymentDriver:
    driver_data = {}
    def __init__(self, driver_data, incoming_data) -> None:
        self.driver_data = {
            'date': driver_data['date'],
            'amount': driver_data['amount'],
            'reference': driver_data['reference'],
            'full_message': incoming_data
        }

    def get_date(self):
        return self.driver_data['date']

    def get_amount(self):
        return self.driver_data['amount']

    def get_reference(self):
        return self.driver_data['reference']

    def get_full_message(self):
        return self.driver_data['full_message']

    def get_json(self):
        return json.dumps(self.driver_data['full_message'])
    
    def is_debit(self):
        return False

    def get_how_send_payment(self):
        return 0

    def get_payment_method_id(self):
        raise NotImplementedError

    def get_data_signature(self):
        raise NotImplementedError

    def valid_signature(self):
        raise NotImplementedError

    def transaction_approved(self):
        raise NotImplementedError


class Bancolombia(PaymentDriver):
    PAYMENT_METHOD_ID = 2 # it comes from the database
    data = {}

    def __init__(self, incoming_data) -> None:
        self.data = {
            'date': incoming_data['date'],
            'amount': incoming_data['amount'],
            'reference': incoming_data['reference']
        }
        super().__init__(self.data, incoming_data)

    def get_payment_method_id(self):
        return self.PAYMENT_METHOD_ID

    def get_data_signature(self):
        return hashlib.md5(self.get_json().encode('utf-8')).hexdigest()

    def valid_signature(self):
        return True

    def transaction_approved(self):
        return True