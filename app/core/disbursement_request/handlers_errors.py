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
                "status":  CreditLinesArrearTypes.ERROR.value,
                "error": str(e),
                "error_date": parse_date(get_now(False), False),
            }
            CreditLinesArrearQuerySet.update(query, data_update)
    return wrapper
