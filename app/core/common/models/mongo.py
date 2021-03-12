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
)
from ..base_classes import BaseDocument
import json

class ProductsModel(DynamicDocument):

    @staticmethod
    def save_record(data):
        record = ProductsModel(**data)
        record.save()

    @staticmethod
    def find(query):
        record = ProductsModel.objects.filter(**query)
        return record[0] if record else []

    @staticmethod
    def drop_collection():
        ProductsModel.objects().delete()


class DisbursementsModel(BaseDocument, Document):
    uuid = StringField()
    contact_id = StringField()
    product_id = StringField()
    credit_line_id = StringField()
    policies = StringField()
    flow_state = StringField()
    flow_state_reason = StringField()
    request_date = StringField()
    plan_start_date = StringField()
    plan_finish_date = StringField(required=False)
    quotas = DictField(required=False)
    calculator_config = DictField(required=False)
    contact_bank = DictField(required=False)
    contact_forms = DictField(required=False)
    principal = FloatField()
    periods = IntField()
    period_type = StringField()
    days_late = IntField()
    is_active = BooleanField()

    @staticmethod
    def save_record(data):
        record = DisbursementsModel(**data)
        record.save()
        return record

    @staticmethod
    def find(query):
        record = DisbursementsModel.objects(**query).first()
        return record

    @staticmethod
    def update(record, data):
        record = DisbursementsModel.objects(**record).modify(**data)
        return record.reload()


class DisbursementHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = DisbursementHistoricalModel(**data)
        record.save()
        return record


class CreditLinesModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = CreditLinesModel(**data)
        record.save()
        return record


    @staticmethod
    def all_uids(query,fields_to_get):
        uids = CreditLinesModel.objects(**query).only(*fields_to_get).exclude('id')
        json_data = uids.to_json()
        json_load = json.loads(json_data)   
        return json_load


class CreditLinesHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = CreditLinesHistoricalModel(**data)
        record.save()
        return record


class ContactsModel(Document):
    pass
