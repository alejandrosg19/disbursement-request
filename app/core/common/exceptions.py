class ContactNotFound(Exception):
    def __init__(self):
        self.code = 100
        self.message = 'contact not found'


class ProductNotFound(Exception):
    def __init__(self):
        self.code = 200
        self.message = 'product not found'


class DisbursementNotFound(Exception):
    def __init__(self):
        self.code = 300
        self.message = 'disbursement not found'
