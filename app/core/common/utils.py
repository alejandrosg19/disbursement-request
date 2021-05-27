import time
import datetime
import json
import re
from os import environ

environ['TZ'] = environ.get('TIMEZONE', 'America/Bogota')
time.tzset()
GENERAL_TIME_FORMAT = '%Y-%m-%d'
GENERAL_DATE_FORMAT = "$date"


def get_now(no_time=None):
    time_format = '%Y-%m-%d %H:%M:%S'
    if no_time is not None:
        time_format = GENERAL_TIME_FORMAT
    return time.strftime(time_format)


def meta_date(date=None, date_format=None):
    time_format = '%Y/%m/%d'
    if not date:
        date = time
    if date_format:
        time_format = GENERAL_TIME_FORMAT
    return date.strftime(time_format)


def parse_date(date, no_time=None):
    time_format = '%Y-%m-%d %H:%M:%S'
    if no_time is not None:
        time_format = GENERAL_TIME_FORMAT
        return datetime.datetime.strptime(date, time_format).date()
    return datetime.datetime.strptime(date, time_format)


def get_end_current_day():
    return datetime.datetime.combine(
        datetime.datetime.today(), datetime.time(23, 59, 59, 999999))


def as_dict(model_instance, array_fields={}):
    if model_instance is None:
        return
    return {c: str(getattr(
        model_instance, c)) for c in (model_instance.__table__.columns.keys(
        ) if array_fields == {} else array_fields)}


def get_date_from_str(date):
    try:
        return date.replace("[", "").replace(
            "]", "").replace(" ", "").split(",")
    except Exception:
        return []


def validate_date(date):
    try:
        return datetime.datetime.strptime(date, GENERAL_TIME_FORMAT)
    except Exception:
        return None


def dictionary_nearest_date(items: list, pivot: str, key_to_compare: str):
    """[summary]
    Args:
        items (list): [list of dict]
        pivot (str): [date to compare]
        key_to_compare (str): [key to get from items]

    Returns:
        [type]: [Dict of key nearest to pivot]
    """
    pivot = datetime.datetime.strptime(pivot, "%Y-%m-%d")
    date = min(items, key=lambda x: abs(
        datetime.datetime.strptime(x[key_to_compare], "%Y-%m-%d") - pivot))
    return date


def format_mongo_object(object_mongo: object) -> dict:
    """[summary]

    Args:
        object_mongo (object): [description]

    Returns:
        dict: [description]
    """

    dictionary = json.loads(object_mongo.to_json())

    if "_id" in dictionary:
        dictionary["id"] = dictionary["_id"]["$oid"]
        dictionary.pop("_id")

    # TODO refactor this
    updated_at = dictionary.get("updated_at", {}).get(
        GENERAL_DATE_FORMAT, None)
    created_at = dictionary.get("created_at", {}).get(
        GENERAL_DATE_FORMAT, None)
    plan_start_date = dictionary.get(
        "plan_start_date", {}).get(GENERAL_DATE_FORMAT, None)
    plan_finish_date = dictionary.get(
        "plan_finish_date", {}).get(GENERAL_DATE_FORMAT, None)

    if updated_at:
        dictionary["updated_at"] = str(object_mongo.updated_at)

    if created_at:
        dictionary["created_at"] = str(object_mongo.created_at)

    if plan_start_date:
        dictionary["plan_start_date"] = str(object_mongo.plan_start_date)

    if plan_finish_date:
        dictionary["plan_finish_date"] = str(object_mongo.plan_finish_date)

    return dictionary


def bytes_to_json(object_bytes: object) -> dict:
    return json.loads(object_bytes.decode("utf-8").replace("'", '"'))


def check_email(email):
    regex = r'^(\w|\.|\_|\-)+[@](\w|\_|\-|\.)+[.]\w{2,3}$'
    return True if re.search(regex, email) else False


def general_info_contact():
    return [
        'general_doc_type_id',
        'doc_nro',
        'email',
        'name',
        'genre'
    ]
