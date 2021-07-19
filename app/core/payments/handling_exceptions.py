from functools import wraps
from config import redis
import logging
from sentry_sdk import (
    capture_message,
    configure_scope
)


def handle_exceptions_payments(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            class_validator = "validate_and_save_disbursements_and_paymets"
            if wrapper.__name__ == class_validator:
                if self.session:
                    self.session.rollback()
                redis.delete(self.key_process)
            # TODO notify erros
            print(e)
            print(self.error)
            with configure_scope() as scope:
                scope.set_extra('errors', str(e))
                scope.set_extra('additional_information', str(self.error))
                capture_message(e)
                logging.error(str(e))
    return wrapper
