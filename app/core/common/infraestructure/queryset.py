import json #only used by rules file, when rules be in the product then delete this line
import os #only used by rules file, when rules be in the product then delete this line

from app.core.common.models.mongo import *
from app.core.common.models.mysql import *


class ProductsQuerySet:
    # def __init__(self):
    #     self.orm = ProductsModel()
    @staticmethod
    def save_record(data):
        ProductsModel.save_record(data)
        return 'all records saved'
    
    def find(query):
        return ProductsModel.find(query)

    @staticmethod
    def drop_collection():
        ProductsModel.drop_collection()
        return 'collection droped'

    @staticmethod
    def get_calculation_steps(product):
        # testing code, in the future the rules will come on the product configuration
        product_uuid = product['uuid']
        file_path = os.getcwd() + '/app/core/common/infraestructure/rules.json'
        with open(file_path) as rules:
            data = json.load(rules)
        return data[product_uuid]['calculator']

class ContactQuerySet:
    @staticmethod
    def find(query):
        return Contacts.find(query)

class DisbursementQuerySet:
    @staticmethod
    def save_record(data):
        result = DisbursementsModel.save_record(data)
        response = {
            'id': result.uuid,
            'uid': str(result.id)
        }
        return response