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
        self.code = 400
        self.message = "credit line already exist"     

class InvalidAmount(Exception):
    def __init__(self):
        self.code = 401
        self.message = "invalid amount, check product configuration"

class InvalidQuotas(Exception):
    def __init__(self):
        self.code = 402
        self.message = "invalid number of quotas, check product configuration"

class CreditLineNotFound(Exception):
    def __init__(self):
        self.code = 403
        self.message = "credit line not found"

class UidIncorrect(Exception):
    def __init__(self):
        self.code = 404
        self.message = "incorrect uid number"  