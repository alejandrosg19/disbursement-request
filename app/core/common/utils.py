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
