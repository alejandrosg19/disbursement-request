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


class DisbursementNotBelong(Exception):
    def __init__(self):
        self.code = 300
        self.message = 'disbursement does not belong to this contact'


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


class CreditLineBlocked(Exception):
    def __init__(self):
        self.code = 405
        self.message = "credit line is blocked"


class PaymentDayInvalid(Exception):
    def __init__(self):
        self.code = 406
        self.message = "payment day is invalid"


class InvalidAmountAllowed(Exception):
    def __init__(self):
        self.code = 407
        self.message = "invalid amount, check product configuration"


class InvalidBase(Exception):
    def __init__(self):
        self.code = 408
        self.message = 'base amount is invalid'


class BalanceNotZero(Exception):
    def __init__(self):
        self.code = 408
        self.message = 'there is still a balance on the credit line'


class DataRequiredBank(Exception):
    def __init__(self):
        self.code = 404
        self.message = "require all the information to create an account"


class ScopeNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = 'No scope were sent or not allowed'


class DataRequredPrepaid(Exception):
    def __init__(self):
        self.code = 404
        self.message = "require all the information to store data prepaid"


class CompanyNotFound(Exception):
    def __init__(self):
        self.code = 404
        self.message = "company not found"


class UserIdRequired(Exception):
    def __init__(self):
        self.code = 400
        self.message = "set an user id"


class ProductConfigNotFound(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'product config not found'


class CalculatorError(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'Error in Calculator'


class DisbursementNotAllowForgiven(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'The disbursement state is not allowed to be forgiven'


class ExceedsAllowedForgiven(Exception):
    def __init__(self):
        self.code = 400
        self.message = 'The value exceeds the max allowed'
