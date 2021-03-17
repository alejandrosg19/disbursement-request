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

class CreditLineExist(Exception):
    def __init__(self):
        self.code = 500
        self.message = "credit line already exist"

class InvalidAmount(Exception):
    def __init__(self):
        self.code = 600
        self.message = "invalid amount, check product configuration"

class InvalidQuotas(Exception):
    def __init__(self):
        self.code = 700
        self.message = "invalid number of quotas, check product configuration"