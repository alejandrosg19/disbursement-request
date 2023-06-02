
class InvalidFormatDate(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'does not match format %Y-%m-%d %H:%M:%S'


class PaymentOtherThanDebt(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'The value of the payment must be the same as the debt'
