from functools import wraps
from app.core.common.infraestructure.queryset import CreditlinesArrearQuerySet
from app.core.common.utils import parse_date, get_now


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
                "error": str(e),
                "error_date": parse_date(get_now(False), False),
            }
            CreditlinesArrearQuerySet.update(query, data_update)
    return wrapper
