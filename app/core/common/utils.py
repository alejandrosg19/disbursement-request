import time
import datetime
from os import environ

environ['TZ'] = environ.get('TIMEZONE', 'America/Bogota')
time.tzset()


def get_now(no_time=None):
    time_format = '%Y-%m-%d %H:%M:%S'
    if no_time is not None:
        time_format = '%Y-%m-%d'
    return time.strftime(time_format)


def parse_date(date, no_time=None):
    time_format = '%Y-%m-%d %H:%M:%S'
    if no_time is not None:
        time_format = '%Y-%m-%d'
        return datetime.datetime.strptime(date, time_format).date()
    return datetime.datetime.strptime(date, time_format)


def as_dict(model_instance, array_fields={}):
    if model_instance is None:
        return
    return {c: str(getattr(
        model_instance, c)) for c in (model_instance.__table__.columns.keys(
        ) if array_fields == {} else array_fields)}


def get_date_from_str(date):
    try:
        return date.replace("[", "").replace(
            "]", "").replace(" ","").split(",")
    except:
        return []


def validate_date(date):
    try:
        return datetime.datetime.strptime(date, '%Y-%m-%d')
    except:
        return None
