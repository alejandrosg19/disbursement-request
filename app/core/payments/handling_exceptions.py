from config import redis
from config import logger
from functools import wraps
from app.core.common.enums import ReleaseCapital as EnumReleaseCapital
from app.core.common.infraestructure.queryset import ReleaseCapitalQuerySet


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
            error = "Errors release capital: {} {}".format(
                self.error,
                e
            )
            logger.error(error)
            record_error_in_capital_release(args[0], error)
    return wrapper


def record_error_in_capital_release(credit_line_id: str, error: str):
    record_release_capital = ReleaseCapitalQuerySet.find({
        'credit_line_id': credit_line_id
    })

    if not record_release_capital:
        return

    ReleaseCapitalQuerySet.update(
        {'id': str(record_release_capital.id)},
        {'status': EnumReleaseCapital.ERROR.value,
         'error': error}
    )


def handle_exceptions_process_payments(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        try:
            return function(self, *args, **kw)
        except Exception as e:
            error = "Errors in process_payments: {} {}".format(
                self.error,
                e
            )
            logger.error(error)
    return wrapper
