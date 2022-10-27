import datetime
from app.core.common.infraestructure.s3_service_provider import (
    S3ServiceProvider
)
from app.core.common.transaction_notifications import (
    NotifyTransaction
)

from config.settings import AWS, TIME_EXPIRE_TMP_DATA
from app.core.common.utils import get_now, meta_date
import math
import json
from mongoengine import (
    # Models type
    Document,
    DynamicDocument,
    # Fields
    StringField,
    IntField,
    BooleanField,
    FloatField,
    DictField,
    DecimalField,
    DateTimeField,
    ListField
)
from ..base_classes import BaseDocument
from app.core.common.enums import CreditLineStatus
from app.core.common.utils import format_mongo_object


class ProductsModel(DynamicDocument):

    @staticmethod
    def save_record(data):
        record = ProductsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        record = ProductsModel.objects.filter(**query)
        return record[0] if record else []

    @staticmethod
    def find_all(format=False):
        records = ProductsModel.objects.all()
        if format:
            return records
        return json.loads(records.to_json()) if records else {}

    @staticmethod
    def find_all_query(query):
        record = ProductsModel.objects.filter(**query)
        return record if record else []

    @staticmethod
    def drop_collection():
        ProductsModel.objects().delete()


class DisbursementsModel(BaseDocument, Document):
    uid = StringField(unique=True)
    uuid = StringField(unique=True)
    contact_id = StringField()
    product_id = StringField()
    credit_line_id = StringField()
    policies = StringField()
    flow_state = StringField()
    flow_state_reason = StringField()
    request_date = DateTimeField(required=False)
    plan_start_date = DateTimeField(required=False)
    plan_finish_date = DateTimeField(required=False)
    quotas = ListField(required=False)
    calculator_config = DictField(required=False)
    contact_bank = DictField(required=False)
    contact_forms = DictField(required=False)
    concept = StringField(required=None)
    meta_info = DictField(required=False)
    principal = DecimalField()
    original_principal = FloatField(required=None)
    periods = IntField()
    period_type = StringField()
    days_late = IntField()
    is_active = BooleanField()
    otp_code = StringField(required=None)
    disbursement_proof = StringField(required=False)
    closed_at = DateTimeField(required=False)
    last_reverse_applied = StringField(required=None)
    payments_plan = ListField(required=False)

    @staticmethod
    def save_record(data):
        record = DisbursementsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        record = DisbursementsModel.objects(**query).first()
        return record

    @staticmethod
    def find_all(query):
        record = DisbursementsModel.objects(**query)
        return record

    @staticmethod
    def filter_records(query, fields_to_get):
        uids = DisbursementsModel.objects(**query) \
            .only(*fields_to_get).exclude('id')
        json_data = uids.to_json()
        json_load = json.loads(json_data)
        return json_load

    @staticmethod
    def find_and_return_paginator(params_paginator, query) -> dict:
        # Get default params -------------------------------------------------
        query['deleted_at'] = None
        per_page = int(params_paginator.get("perPage", 15))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        disbursements = DisbursementsModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = DisbursementsModel.objects(**query).count()

        disbursements = disbursements if disbursements else []
        return {
            "disbursements": disbursements,
            "pagination": {
                "count": len(disbursements),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }

    @staticmethod
    def update(record, data):
        record = DisbursementsModel.objects(**record).modify(**data)
        NotifyTransaction.notify(record.reload())
        return record.reload()

    @staticmethod
    def find_order(query, order):
        disbursement = DisbursementsModel.objects(**query).order_by(order)
        return disbursement

    @staticmethod
    def save_meta(record, column, data):
        disbursement_id = record['id']
        file = data['file']
        filename = data['filename']
        file_path = f'{column}/{meta_date()}/{disbursement_id}/{filename}'
        bucket = AWS['disbursement_bucket']
        S3ServiceProvider.put_file(file, file_path, bucket)
        data_to_update = {
            "disbursement_proof": file_path
        }
        record = DisbursementsModel.objects(**record).modify(**data_to_update)
        return record.reload()

    @staticmethod
    def delete_all(query, fields_to_get={}):
        records = DisbursementsModel.objects(**query) \
            .only(*fields_to_get)

        records_dict = [format_mongo_object(record, [], fields_to_get)
                        for record in records]

        records.delete()

        return records_dict


class DisbursementHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = DisbursementHistoricalModel(**data)
        record.save()
        return record


class CreditLinesModel(BaseDocument, Document):
    uuid = StringField()
    uid = StringField()
    contact_id = StringField()
    product_id = StringField()
    is_active = BooleanField()
    is_blocked = BooleanField()
    state = StringField()
    payment_day = IntField()
    base = FloatField()
    amount_allowed = FloatField()
    amount_enabled = FloatField()
    balance = FloatField()
    max_quotas_allowed = IntField()
    credit_request_id = StringField()
    valid_till = StringField()

    @staticmethod
    def save_record(data):
        record = CreditLinesModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def check_if_exist(query, states):
        credit_line = CreditLinesModel.objects(
            state__nin=states,
            **query
        )
        return credit_line[0] if credit_line else []

    @staticmethod
    def get_by_line(query):
        line = CreditLinesModel.objects(**query).first()
        return line

    @staticmethod
    def filter_records(query, fields_to_get):
        uids = CreditLinesModel.objects(**query) \
            .only(*fields_to_get).exclude('id')
        json_data = uids.to_json()
        json_load = json.loads(json_data)
        return json_load

    @staticmethod
    def get_by_contact_and_line(query):
        states = [CreditLineStatus.PAID.value, CreditLineStatus.REJECTED.value]
        credit_line = CreditLinesModel.objects(
            state__nin=states,
            **query
        )
        return credit_line[0] if credit_line else []

    @staticmethod
    def get_by_contact(query):
        states = [CreditLineStatus.PAID.value, CreditLineStatus.REJECTED.value]
        credit_line = CreditLinesModel.objects(
            state__nin=states,
            **query
        )
        return credit_line

    @staticmethod
    def update(record, data):
        record = CreditLinesModel.objects(**record).modify(**data)
        NotifyTransaction.notify(record.reload())
        return record.reload()

    @staticmethod
    def states(state):
        state = str(state).lower()
        data = {
            'allowed': {
                'name': 'allowed',
                'descripcion': 'no blocking at all'
            },
            'late': {
                'name': 'late',
                'descripcion': 'client has lite payments'
            },
            'penalized': {
                'name': 'penalized',
                'descripcion': 'client is penalized'
            },
            'paid': {
                'name': 'paid',
                'descripcion': 'paid and disabled by product rules,'
                'product does not allow capital'
            },
            'rejected': {
                'name': 'rejected',
                'descripcion': 'the credit line was rejected'
            },
        }
        return (data[state]['name'] if state in data.keys() else None)

    @staticmethod
    def find(query):
        record = CreditLinesModel.objects.filter(**query).first()
        return record

    @staticmethod
    def find_all(query):
        record = CreditLinesModel.objects.filter(**query)
        return record

    @staticmethod
    def find_and_return_paginator(params_paginator, query) -> dict:
        # Get default params -------------------------------------------------
        per_page = int(params_paginator.get("perPage", 10))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        credit_lines = CreditLinesModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = CreditLinesModel.objects(**query).count()

        credit_lines = credit_lines if credit_lines else []
        return {
            "credit_lines": credit_lines,
            "pagination": {
                "count": len(credit_lines),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }


class CreditLinesRequestModel(BaseDocument, Document):
    uid = StringField(unique=True)
    email = StringField()
    amount = FloatField()
    type_request = StringField()
    status = StringField()
    credit_line_uid = StringField()
    note = StringField(required=False)
    updates = ListField(required=False)

    @property
    def current_amount(self):
        query = {"uid": self.credit_line_uid}
        credit_line = CreditLinesModel.objects.filter(**query).first()
        return credit_line.amount_allowed if credit_line else None

    @staticmethod
    def save_record(data):
        record = CreditLinesRequestModel(**data)
        record.save()
        return record

    @staticmethod
    def update(record, data):
        record = CreditLinesRequestModel.objects(**record).modify(**data)
        return record.reload()

    @staticmethod
    def find(query):
        record = CreditLinesRequestModel.objects.filter(**query).first()
        return record

    @staticmethod
    def find_and_return_paginator(params_paginator, query) -> dict:
        # Get default params -------------------------------------------------
        per_page = int(params_paginator.get("perPage", 10))
        page_number = int(params_paginator.get("pageNumber", 1))
        order = params_paginator.get('orderBy', 'created_at')
        offset = (page_number - 1) * per_page
        # Build query ---------------------------------------------------------
        credit_lines_requests = CreditLinesRequestModel.objects(
            **query).order_by(order).skip(offset).limit(per_page)

        count = CreditLinesRequestModel.objects(**query).count()

        credit_lines_requests = credit_lines_requests if credit_lines_requests else []
        return {
            "credit_lines_requests": credit_lines_requests,
            "pagination": {
                "count": len(credit_lines_requests),
                "lastPage": math.ceil(count / per_page),
                "perPage": per_page,
                "currentPage": page_number,
                "total": count
            }
        }

    @staticmethod
    def filter_records(query, fields_to_get):
        uids = CreditLinesRequestModel.objects(**query) \
            .only(*fields_to_get).exclude('id')
        json_data = uids.to_json()
        json_load = json.loads(json_data)
        return json_load


class CreditRequestModel(DynamicDocument):
    @staticmethod
    def find(query):
        record = CreditRequestModel.objects.filter(**query).first()
        return record

    @staticmethod
    def save_data(data):
        record = CreditRequestModel(**data)
        record.save()
        return record

    @staticmethod
    def delete(query):
        record = CreditRequestModel.objects(**query)
        if record:
            record.delete()

        return record


class CreditLinesHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = CreditLinesHistoricalModel(**data)
        record.save()
        return record


class PrepaidsModel(BaseDocument, Document):
    uuid = StringField()
    disbursement_id = StringField()
    items = DictField(required=False)

    @staticmethod
    def save_record(data):
        record = PrepaidsModel(**data)
        record.save()
        return record

    @staticmethod
    def find(query, date=None):
        prepaid = PrepaidsModel.objects(**query).first()
        return json.loads(prepaid.to_json()) if prepaid else {}

    @staticmethod
    def update(query, data):
        record = PrepaidsModel.objects(**query).modify(**data)
        return record.reload()

    @staticmethod
    def delete_find(query):
        record = PrepaidsModel.objects(**query).first()
        if record:
            record.delete()

        return {'msg': 'record delete'}

    @staticmethod
    def find_all():
        records = PrepaidsModel.objects.all()
        return records


class CompaniesModel(BaseDocument, Document):
    uuid = StringField()
    name = StringField()
    slug = StringField()
    description = StringField()

    @staticmethod
    def save_record(data):
        record = CompaniesModel(**data)
        record.save()
        return record

    @staticmethod
    def find(query, date=None):
        companie = CompaniesModel.objects(**query).first()
        return json.loads(companie.to_json()) if companie else {}

    @staticmethod
    def update(query, data):
        record = CompaniesModel.objects(**query).modify(**data)
        return record.reload()


class ContactsModel(BaseDocument, Document):
    uuid = StringField()
    document = StringField()
    email = StringField()
    name = StringField()
    deleted_at = DateTimeField(default=None)

    @staticmethod
    def save_record(data):
        record = ContactsModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = ContactsModel.objects.filter(**query).first()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find_all():
        records = ContactsModel.objects.all()
        return records

    @staticmethod
    def update(query, data):
        record = ContactsModel.objects(**query).modify(**data)
        NotifyTransaction.notify(record)
        return record


class ExternalProducts(DynamicDocument):

    @staticmethod
    def save_record(data):
        record = ExternalProducts(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        record = ExternalProducts.objects.filter(**query)
        return record[0] if record else []

    @staticmethod
    def find_all():
        records = ExternalProducts.objects.all()
        return json.loads(records.to_json()) if records else {}

    @staticmethod
    def find_all_query(query):
        record = ExternalProducts.objects.filter(**query)
        return record if record else []

    @staticmethod
    def update(query, data):
        record = ExternalProducts.objects(**query).modify(**data)
        return record

    @staticmethod
    def update_all(query, data):
        record = ExternalProducts.objects(**query).update(**data)
        return record


class ReverseModel(BaseDocument, Document):
    reference = StringField(unique=True)
    credit_lines = ListField(required=False)
    disbursement = ListField(required=False)
    products = ListField(required=False)
    meta_info = DictField(required=False)
    disbursement_id = StringField(required=False)

    @staticmethod
    def save_record(data):
        record = ReverseModel(**data)
        record.save()
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = ReverseModel.objects.filter(**query).first()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find_all():
        records = ReverseModel.objects.all()
        return records

    @staticmethod
    def update(query, data):
        record = ReverseModel.objects(**query).modify(**data)
        NotifyTransaction.notify(record)
        return record

    @staticmethod
    def find_all_query(query):
        record = ReverseModel.objects.filter(**query)
        return record if record else []


class TmpData(Document):
    created = DateTimeField(default=datetime.datetime.utcnow)
    key = StringField()
    data = StringField()
    meta = {
        'indexes': [
            {'fields': ['created'], 'expireAfterSeconds': TIME_EXPIRE_TMP_DATA}
        ]
    }

    @staticmethod
    def save_record(data):
        record = TmpData(**data)
        record.save()
        return record

    @staticmethod
    def delete(query):
        record = TmpData.objects(**query)
        if record:
            record.delete()

    @staticmethod
    def find(query):
        record = TmpData.objects.filter(**query).first()
        return format_mongo_object(record).get("data") if record else []


class LogsModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = LogsModel(**data)
        record.save()
        return "Success"


class PaymentRequest(BaseDocument, Document):
    uuid = StringField()
    credit_line_id = StringField()
    sign = StringField()
    date_to_calculate = DateTimeField()
    sign = StringField()
    freezed_on = StringField()
    amount = FloatField()
    reference = StringField()
    amount_applied = FloatField()
    disbursement_id = StringField()
    contact_id = StringField()
    payment_id = StringField()
    payment_method_id = IntField()
    user_id = IntField()
    is_debit = StringField()
    meta_request = StringField()
    meta_calculator = StringField()
    application_amount = DictField()
    is_calculated = IntField()
    processed_at = DateTimeField()
    created_at = DateTimeField()
    updated_at = DateTimeField()
    deleted_at = DateTimeField(default=None)

    @staticmethod
    def find(query, get_obj=None):
        query['deleted_at'] = None
        payment_request = PaymentRequest.objects.filter(**query).first()

        if get_obj:
            return payment_request
        return format_mongo_object(payment_request) if payment_request else None

    @staticmethod
    def find_by_query(query, get_obj=None):
        query['deleted_at'] = None
        payment_request = PaymentRequest.objects.filter(**query).first()

        if get_obj:
            return payment_request
        return format_mongo_object(payment_request) if payment_request else None

    @staticmethod
    def find_all_by_query(query):
        payment_request = PaymentRequest.objects.filter(**query)
        print(payment_request)
        return json.loads(payment_request.to_json()) if payment_request else {}

    @staticmethod
    def save_meta(query, column, data):
        query['deleted_at'] = None
        record = PaymentRequest.objects.filter(**query).first()
        file_path = (
            f'payment_request/{column}/{meta_date()}/{record.sign}.json')
        bucket = AWS['payment_bucket']
        S3ServiceProvider.put(data, file_path, bucket)
        data = {}
        data["updated_at"] = get_now()
        data[column] = file_path

        record = PaymentRequest.objects(**query).modify(**data)

        return record.reload()

    @staticmethod
    def get_meta(query, column):
        record = PaymentRequest.objects.filter(**query).first()
        file_path = getattr(record, column)
        bucket = AWS['payment_bucket']
        data = S3ServiceProvider.get(file_path, bucket)
        return data

    @staticmethod
    def save_record(data):
        data["created_at"] = get_now()
        record = PaymentRequest(**data)
        record.save()
        return format_mongo_object(record) if record else None

    @staticmethod
    def find_all_by_query_date(query):
        date_from = query.get("date_from", None)
        date_to = query.get("date_to", None)
        payment_requests = PaymentRequest.objects.filter(**{
            "updated_at__gte": date_from,
            "updated_at__lte": date_to,
            "deleted_at": None
        })
        return json.loads(payment_requests.to_json()) if payment_requests else {}

    @staticmethod
    def update(query, data):
        query['deleted_at'] = None
        data['updated_at'] = get_now()
        record = PaymentRequest.objects(**query).modify(**data)
        return record.reload() if record else {}

    @staticmethod
    def delete(query):
        record = PaymentRequest.objects(**query).modify(**{
            "deleted_at": get_now()
        })
        return record.reload() if record else {}

    @staticmethod
    def get_unprocessed_payments():
        record = PaymentRequest._get_collection().aggregate(
            [
                {'$match': {
                    "processed_at": None,
                    "deleted_at": None,
                    "credit_line_id__ne": None, }
                 },
                {'$group': {
                    '_id': '$credit_line_id',
                    'id': {'$first': '$_id'},
                    'credit_line_id': {'$first': '$credit_line_id'},
                    'date_to_calculate': {'$first': '$date_to_calculate'}, }
                 },
                {
                    '$sort': {
                        'date_to_calculate': 1
                    }
                }
            ])

        return [dict(pay) for pay in record] if record else []


class PaymentMethods(BaseDocument, Document):
    uuid = StringField()
    name = StringField()
    banks_id = IntField()
    payment_type_id = IntField()
    deleted__at = StringField(default=None)

    @staticmethod
    def find(query):
        query['deleted_at'] = None
        record = PaymentMethods.objects.filter(**query).first()
        return format_mongo_object(record) if record else None

    @staticmethod
    def return_all_data():
        payment_methods = PaymentMethods.objects().all()
        return json.loads(payment_methods.to_json()) if payment_methods else {}
