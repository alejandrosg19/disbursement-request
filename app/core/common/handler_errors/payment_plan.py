from functools import wraps
from config import logger
from app.core.common.exceptions import CalculatorError


def handle_exceptions_payment_plan(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            logger.info(f"Error Calculator {e}")
            raise CalculatorError(e)
    return wrapper
