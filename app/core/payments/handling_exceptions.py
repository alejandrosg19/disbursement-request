from functools import wraps
from config import logger
from config import redis


def handle_exceptions_payments(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            if wrapper.__name__ == "validate_and_save_disbursements_and_paymets":
                if self.session:
                    self.session.rollback()
                redis.delete(self.key_process)
            logger.error("Errors release capital: {} {}".format(
                self.error,
                e
            ))
    return wrapper
