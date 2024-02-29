import time
import datetime
import json
import ast
import re
from os import environ
import uuid
from bson import json_util
from dateutil import parser
from datetime import timedelta

environ['TZ'] = environ.get('TIMEZONE', 'UTC')
time.tzset()
GENERAL_TIME_FORMAT = '%Y-%m-%d'
GENERAL_FULL_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
GENERAL_DATE_FORMAT = "$date"
GENERAL_SHORT_TIME_FORMAT = "%Y-%m"


def get_now(no_time=None):
    time_format = GENERAL_FULL_TIME_FORMAT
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
    time_format = GENERAL_FULL_TIME_FORMAT
    if no_time is not None:
        time_format = GENERAL_TIME_FORMAT
        return datetime.datetime.strptime(date, time_format).date()
    return datetime.datetime.strptime(date, time_format)


def str_date(date, no_time=None):
    time_format = GENERAL_FULL_TIME_FORMAT
    if no_time is not None:
        time_format = GENERAL_TIME_FORMAT
        return datetime.datetime.strftime(date, time_format)
    return datetime.datetime.strftime(date, time_format)


def date_with_milliseconds(date=None):
    time_format = '%Y-%m-%d %H:%M:%S.%f'
    if not date:
        date = datetime.datetime.now()

    return date.strftime(time_format)


def long_date(date):
    return date + ' 00:00:00' if len(date.split(" ")) == 1 else date


def short_date(date):
    return date if len(date.split(" ")) == 1 else date.split(" ")[0]


def get_end_current_day():
    return datetime.datetime.combine(
        datetime.datetime.today(), datetime.time(23, 59, 59, 999999))


def add_or_substract_time(date, type_and_time, operation=None):
    return ((date + datetime.timedelta(**type_and_time))
            if operation else (date - datetime.timedelta(**type_and_time)))


def as_dict(model_instance, array_fields={}):
    if model_instance is None:
        return
    return {c: str(getattr(
        model_instance, c)) for c in (model_instance.__table__.columns.keys(
        ) if array_fields == {} else array_fields)}


def get_date_from_str(date: str) -> list:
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


def validate_full_date(date):
    try:
        return datetime.datetime.strptime(date, GENERAL_FULL_TIME_FORMAT)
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
    pivot = datetime.datetime.strptime(pivot, GENERAL_TIME_FORMAT)
    date = min(items, key=lambda x: abs(
        datetime.datetime.strptime(x[key_to_compare], GENERAL_TIME_FORMAT) - pivot))
    return date


def format_mongo_object(object_mongo: object,
                        items_to_exclude: list = None,
                        items_to_keep: list = []) -> dict:
    """[summary]

    Args:
        object_mongo (object): [description]

    Returns:
        dict: [description]
    """
    if not object_mongo:
        return object_mongo

    dictionary = json.loads(object_mongo.to_json(
    )) if not isinstance(object_mongo, dict) else object_mongo

    if "_id" in dictionary:
        dictionary["id"] = dictionary["_id"]["$oid"]
        dictionary.pop("_id")

    # this is because not all records has those attributes
    created_at = None
    updated_at = None
    try:
        plan_start_date = dictionary.get(
            "plan_start_date", {}).get(GENERAL_DATE_FORMAT, None)
        plan_finish_date = dictionary.get(
            "plan_finish_date", {}).get(GENERAL_DATE_FORMAT, None)
        request_date = dictionary.get(
            "request_date", {}).get(GENERAL_DATE_FORMAT, None)
        created_at = dictionary.get(
            "created_at", {}).get(GENERAL_DATE_FORMAT, None)
        updated_at = dictionary.get(
            "updated_at", {}).get(GENERAL_DATE_FORMAT, None)
    except AttributeError:
        pass

    if plan_start_date:
        dictionary["plan_start_date"] = str(object_mongo.plan_start_date)

    if plan_finish_date:
        dictionary["plan_finish_date"] = str(object_mongo.plan_finish_date)

    if request_date:
        dictionary["request_date"] = str(object_mongo.request_date)

    if created_at:
        dictionary["created_at"] = str(object_mongo.created_at)

    if updated_at:
        dictionary["updated_at"] = str(object_mongo.updated_at)

    if items_to_exclude and isinstance(items_to_exclude, list):
        for item in items_to_exclude:
            dictionary.pop(item, None)

    if items_to_keep:
        dictionary = {key: value for key, value in dictionary.items(
        ) if key in items_to_keep}
    return dictionary


def format_quotas(quotas: list, list_to_exclude: list) -> list:
    new_quotas = []
    for quota in quotas:
        for item in list_to_exclude:
            quota.pop(item, None)
            new_quotas.append(quota)

    return new_quotas


def bytes_to_json(object_bytes: object) -> dict:
    return json.loads(object_bytes.decode("utf-8").replace("'", '"'))


def check_email(email):
    regex = r'^[\w._-]+@[\w._-]+[.]\w{2,3}$'  # NOSONAR
    return True if re.search(regex, email) else False


def general_info_contact():
    return [
        'document',
        'email',
        'name',
    ]


def format_date_rfc_3339(date):
    if date:
        return parser.parse(date).isoformat()
    return date


def dict_to_redis_format(dict: dict) -> str:
    return ast.literal_eval(json.dumps(dict))


def bytes_to_dict(data: bytes) -> dict:
    json_data = json.dumps(json.loads(data))
    return json.loads(
        json_data, object_hook=json_util.object_hook)


def current_milli_time():
    return round(time.time() * 1000)


def last_day_month(date: str = None, year: str = None, month: str = None):
    if date:
        year = date.split('-')[0]
        month = date.split('-')[1]

    if not year:
        year = datetime.datetime.now().strftime('%Y')

    if not month:
        month = datetime.datetime.now().strftime('%m')

    year = int(year)
    month = int(month)

    month = 1 if month == 12 else month

    last_day = datetime.date(year, month, 1).replace(
        day=1,
        month=datetime.date(year, month, 1).month + 1
    ) - timedelta(days=1)

    return str(last_day).split('-')[2]


def get_last_month():
    today = datetime.date.today()
    first = today.replace(day=1)
    last_month = first - datetime.timedelta(days=1)
    return last_month.strftime(GENERAL_SHORT_TIME_FORMAT)


def info_dates_extract():
    """
    Returns:
        actual_date: "AAAA-MM-DD"
        last_period: "AAAA-MM-DD"
        period_date: "AAAA-MM"
    """
    today = datetime.date.today()
    last_month = today - datetime.timedelta(days=30)
    return (
        str(today.strftime(GENERAL_TIME_FORMAT)),
        str(last_month.strftime(GENERAL_TIME_FORMAT)),
        str(last_month.strftime(GENERAL_SHORT_TIME_FORMAT)),
    )


def info_dates_extract_product():
    """
    Returns:
        actual_date: "AAAA-MM-DD"
        last_period: "AAAA-MM-DD"
        period_date: "AAAA-MM"
    """
    today = datetime.date.today()
    last_month = today - datetime.timedelta(days=30)
    return (
        "{}-{}".format(
            str(last_month.strftime(GENERAL_SHORT_TIME_FORMAT)),
            last_day_month(str(last_month.strftime(GENERAL_SHORT_TIME_FORMAT)))
        ),
        "{}-01".format(
            str(last_month.strftime(GENERAL_SHORT_TIME_FORMAT))
        ),
        str(last_month.strftime(GENERAL_SHORT_TIME_FORMAT)),
    )


def format_value(value):
    if value:
        value = str(value)
        value = "{:2f}".format(float(value))
        return "{:,}".format(float(value))
    return value


def validate_bool(value):
    default_values = ["True", "true", True, 1, "1"]

    if value in default_values:
        return True

    return False


def is_valid_uuid(value):
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


def ms_to_date(ms):
    if ms:
        return str(datetime.datetime.fromtimestamp(ms / 1000.0)
                   ).replace("T", " ")
    return ms


def validate_query(query: str, expression_allowed: str, expression_not_allowed: str):
    result_not_allowed = re.compile(expression_not_allowed, re.IGNORECASE)

    result_allowed = re.compile(expression_allowed, re.IGNORECASE)

    if result_not_allowed.search(query) or not result_allowed.search(query):
        return False
    else:
        return True


def merge_dicts(dict_base: dict = {}, dict_to_merge: dict = {}) -> dict:
    if not dict_base or not dict_to_merge:
        return dict_base

    for key, value in dict_to_merge.items():
        if key in dict_base:
            if isinstance(value, dict) and isinstance(dict_base[key], dict):
                merge_dicts(dict_base[key], value)
            elif not isinstance(value, dict):
                dict_base[key] += value
        elif isinstance(value, dict):
            merge_dicts(dict_base, value)
    return dict_base


def validate_tags(tags, tags_to_validate):
    assigned_tags = {tag["tag"].lower() for tag in tags if tag["assigned"]}
    for item in tags_to_validate:
        if item.lower() in assigned_tags:
            return True
    return False


def delete_keys(data: dict, keys_to_delete: list) -> dict:
    """_summary_

    Args:
        data (dict): {
            "value1":{
                "value2":1
            },
            "value4":[
                {
                    "value4":1
                }
            ]
        }
        keys_to_delete (list): ["value1.value2", "value3.0.value4"]

    Returns:
        dict: dict with keys deleted
    """
    def delete_recursive(obj, keys):
        if not keys:
            return
        key = keys[0]
        if isinstance(obj, list):
            for item in obj:
                delete_recursive(item, keys)
        elif isinstance(obj, dict):
            if key in obj:
                if len(keys) == 1:
                    del obj[key]
                else:
                    delete_recursive(obj[key], keys[1:])
            else:
                for value in obj.values():
                    delete_recursive(value, keys)

    for key in keys_to_delete:
        keys = key.split('.')
        delete_recursive(data, keys)

    return data
