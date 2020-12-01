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


class DisbursementHistoriesModel(Document):
    pass


class CreditLinesModel(Document):
    pass


class CreditLinesHistoryModel(Document):
    pass


class ContactsModel(Document):
    pass
