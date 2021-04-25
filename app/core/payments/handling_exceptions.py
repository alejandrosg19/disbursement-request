from functools import wraps
from config import redis


def handle_exceptions_payments(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception:
            if self.session:
                self.session.rollback()
            redis.delete(self.payment_id)

            #TODO notify erros
    return wrapper
