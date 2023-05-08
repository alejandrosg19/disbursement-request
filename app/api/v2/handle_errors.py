import logging
import traceback
import falcon
from functools import wraps
from sentry_sdk import (
    capture_message,
    configure_scope
)
from config import logger
from app.core.common.utils import get_now


def handle_exceptions_routers(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            format_error(e, args[1])
    return wrapper


def _handle_exception(error, back_trace):
    server_error = None
    message = {
        'date': get_now()
    }
    if hasattr(error, 'code'):
        incoming_message = error.message if "message" in dir(
            error) else str(error)
        message["status_code"] = error.code
        message["message"] = incoming_message
        server_error: False
    else:
        message["status_code"] = 500
        message["message"] = "error sent to error logs"
        logger.warning(str(
            back_trace).replace("python3.6", "").replace(
                "python3.9", "").replace(
                    "version", "").replace(
                        "python", ""))
        server_error: True
        with configure_scope() as scope:
            scope.set_extra('errors', str(error))
            scope.set_extra('back_trace', str(back_trace))
            capture_message(error)
            logging.error(str(error))
    message['error'] = str(error)
    return (message, server_error)


def format_error(error, response):
    message, server_error = _handle_exception(
        error, traceback.format_exc())
    response.status = falcon.HTTP_500 if server_error else falcon.HTTP_400
    response.media = message
