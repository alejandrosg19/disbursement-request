from functools import wraps
from config import redis


def handle_exceptions_payments(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            if self.session:
                self.session.rollback()
            redis.delete(self.key_process)
            # TODO notify erros
            print(e)
            print(self.error)
    return wrapper
