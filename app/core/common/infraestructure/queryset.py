import json
from config import settings

from app.core.common.models.mongo import (
    ProductsModel,
    DisbursementsModel,
    DisbursementHistoricalModel,
    CreditLinesModel,
    CreditLinesHistoricalModel,
)
from app.core.common.models.mysql import (
    Contacts,
    Payments,
    CreditLines
)
from app.core.common.utils import get_now


# This collection is not meant to be used for updating
class ProductsQuerySet:
    @staticmethod
    def save_record(data):
        ProductsModel.save_record(data)
        return 'all records saved'

    @staticmethod
    def find(query):
        return ProductsModel.find(query)

    @staticmethod
    def drop_collection():
        ProductsModel.drop_collection()
        return 'collection droped'

    @staticmethod
    def get_calculation_config(product: dict) -> dict:
        """
            Args:
                product (dict)
            Returns:
                dict calculator_steps or None
        """

        # TODO testing code
        '''
        testing code, in the future the rules will come on
        the product configuration
        '''
        product_uuid = product['uuid']
        calculator_steps = None
        with open(settings.FILE_RULES) as rules:
            data = json.load(rules)
        if product_uuid in data:
            calculator_steps = data[product_uuid]['calculator_config']
        return calculator_steps

    @staticmethod
    def get_transitions_config(product: dict) -> dict:
        """
            Args:
                product (dict)
            Returns:
                dict disbursement_transitions or None
        """

        # TODO testing code
        ''' testing code, in the future the transitions will
        come on the product configuration'''
        product_uuid = product['uuid']
        disbursement_transitions = None
        with open(settings.FILE_RULES) as rules:
            data = json.load(rules)
        if product_uuid in data:
            disbursement_transitions = data[product_uuid]['transitions']
        return disbursement_transitions


class ContactQuerySet:
    @staticmethod
    def find(query):
        return Contacts.find(query)


class DisbursementQuerySet:
    @staticmethod
    def save_record(data):
        result = DisbursementsModel.save_record(data)
        historical_data = data
        historical_data['disbursement_id'] = str(result.id)
        DisbursementHistoricalModel.save_record(historical_data)
        response = {
            'id': result.uuid,
            'uid': str(result.id)
        }
        return response

    @staticmethod
    def find(query):
        result = DisbursementsModel.find(query)
        return result

    @staticmethod
    def find_before_current(**kwargs):
        """Find first :obj:`Disbursements` by given params
        Args:
            kwargs
        Returns:
            Disbursements
        """
        _ = ["disbursement-request-completed",
             "disbursement-request-paid"
             ]  # TODO change by constants status

        result = DisbursementsModel.objects(
            **kwargs,
            flow_state__in=_
        ).order_by('-created_at').first()

        return result

    @staticmethod
    def find_all(**kwargs):
        """Find first :obj:`Disbursements` by given params
        Args:
            kwargs
        Returns:
            Disbursements
        """
        result = DisbursementsModel.objects(
            **kwargs,
        ).order_by('created_at').all()

        return result

    @staticmethod
    def update(record, data):
        data['updated_at'] = get_now()
        result = DisbursementsModel.update(record, data)
        historical_data = result
        # historical_data['disbursement_id'] = str(result.id) #TODO
        historical_data['created_at'] = get_now()
        historical_data['updated_at'] = get_now()
        DisbursementHistoricalModel.save_record(historical_data.to_mongo())

        return result


class PaymentsQuerySet:
    @staticmethod
    def find(date, data):
        result = Payments.find(date, data)
        return result


class CreditLinesQuerySet:
    @staticmethod
    def save_record(data):
        result = CreditLinesModel.save_record(data)
        historical_data = data
        historical_data['credit_line_id'] = str(result.id)
        CreditLinesHistoricalModel.save_record(historical_data)
        response = {
            'uid': str(result.id)
        }
        return response

    @staticmethod
    def filter_records(query, fields_to_get={}):
        return CreditLinesModel.all_uids(query, fields_to_get)


class CreditLineSqlQuerySet:
    @staticmethod
    def filter_records(query, fields_to_get={}):
        return CreditLines.all_uids(query, fields_to_get)
