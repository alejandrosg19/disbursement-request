from config import logger
from functools import wraps


def handle_exceptions_notify(function):
    @wraps(function)
    def wrapper(*args, **kw):
        try:
            return function(*args, **kw)
        except Exception as e:
            error = f"wrapper error {e}"
            logger.error(error)
    return wrapper
