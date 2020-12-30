from mongoengine import *

class ProductsModel(DynamicDocument):

    @staticmethod
    def save_record(data):
        record = ProductsModel(**data)
        record.save()

    @staticmethod
    def find(query):
        record = ProductsModel.objects.get(**query)
        return record

    @staticmethod
    def drop_collection():
        ProductsModel.objects().delete()


class DisbursementsModel(DynamicDocument):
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


class CreditLinesHistoricalModel(DynamicDocument):
    @staticmethod
    def save_record(data):
        record = CreditLinesHistoricalModel(**data)
        record.save()
        return record


class ContactsModel(Document):
    pass
