from functools import wraps
from config import logger
from app.core.common.exceptions import CalculatorError


def handle_exceptions_payment_plan(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            data = {
                "url": self.response.url,
                "data_sent": self.params
            }
            logger.error("Error in calculadora: {}".format(data))
            raise CalculatorError(f"{e} data sent: {data}")
    return wrapper
