from config import logger
from functools import wraps
from app.core.common.utils import parse_date, get_now
from app.core.common.enums import CreditLinesArrearTypes
from app.core.common.infraestructure.queryset import CreditLinesArrearQuerySet


def handle_exceptions_credit_arrears(function):
    @wraps(function)
    def wrapper(*args, **kw):
        try:
            return function(*args, **kw)
        except Exception as e:
            query = {
                "id": args[0]['process_id']
            }
            data_update = {
                "status": CreditLinesArrearTypes.ERROR.value,
                "error": str(e),
                "error_date": parse_date(get_now(False), False),
            }
            CreditLinesArrearQuerySet.update(query, data_update)
    return wrapper


def handle_exceptions_notify_app(function):
    @wraps(function)
    def wrapper(*args, **kw):
        try:
            return function(*args, **kw)
        except Exception as e:
            data_error = f"Error in notify_about_to_be_late_or_after, msg: {e}, args: {args}"
            logger.error(data_error)
    return wrapper
