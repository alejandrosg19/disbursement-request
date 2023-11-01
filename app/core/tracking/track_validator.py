from functools import wraps
from app.core.common.exceptions import Accessdenied
from app.core.common.infraestructure.queryset import TrackingQuerySet


def validate_and_save_track(function):
    @wraps(function)
    def wrapper(self, *args, **kw):
        arguments = args[0]
        email = arguments.get('email')
        sd = arguments.get('sd')
        if not email or not sd:
            raise Accessdenied

        TrackingQuerySet.save_record({
            "email": email,
            "service_desk": sd
        })
        return function(self, *args, **kw)
    return wrapper
