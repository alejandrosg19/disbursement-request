from functools import wraps
from config import logger


def handle_exceptions_payment_plan(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            logger.info(f"Error Pay plan {e}")
            raise e
    return wrapper
