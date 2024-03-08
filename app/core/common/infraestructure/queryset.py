import json
from app.core.common.models.mongo import (
    ProductsModel,
    DisbursementsModel,
    DisbursementHistoricalModel,
    CreditLinesModel,
    CreditLinesHistoricalModel,
    PrepaidsModel,
    CompaniesModel,
    ContactsModel,
    CreditRequestModel,
    ExternalProducts,
    ReleaseCapital,
    ReverseModel,
    CreditLinesRequestModel,
    CreditLinesArrearModel,
    StorePreviusData,
    TmpData,
    TmpDataLinesPublish,
    UpdateCreditRequestModel,
    TemplateModel,
    TrackingModel,
    ClientCloseToArrear
)
from app.core.common.models.mysql import (
    Payments,
    PaymentReturns,
    CreditLines,
    PaymentRequest,
    PaymentMethods,
    ApplicationFreezes,
    PaymentType
)

from app.core.common.utils import get_now, format_mongo_object
from app.core.common.exceptions import NotDataProducts
from app.core.common.enums import DisbursementStatus


# This collection is not meant to be used for updating
class ProductsQuerySet:
    @staticmethod
    def save_record(data):
        return ProductsModel.save_record(data)

    @staticmethod
    def find(query):
        return ProductsModel.find(query)

    @staticmethod
    def find_all(format=False):
        return ProductsModel.find_all(format)

    @staticmethod
    def find_all_query(query):
        return ProductsModel.find_all_query(query)

    @staticmethod
    def find_product_by_companie(companie_uuid: str) -> list:
        """[summary]

        Args:
            companie_uuid (str): companie_uuid

        Returns:
            list: [list_ uid products]
        """
        products = ProductsQuerySet.find_all_query({
            "company__uuid": companie_uuid
        })

        return [product.uuid for product in products]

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

        calculator_config = getattr(product, 'calculator_config', None)
        charges = getattr(product, 'charges', None)
        if charges:
            calculator_config["charges"] = charges

        if not calculator_config:
            raise NotDataProducts('calculator_config')

        return calculator_config

    @staticmethod
    def get_transitions_config(product: object) -> dict:
        """
            Args:
                product (dict)
            Returns:
                dict disbursement_transitions or None
        """

        transitions = getattr(product, 'transitions', None)

        if not transitions:
            raise NotDataProducts('transitions')

        return transitions

    @staticmethod
    def get_is_open_state(product: object) -> dict:
        open_transitions = getattr(product, 'is_open_state', [])

        return open_transitions


class ContactQuerySet:
    @staticmethod
    def find(query):
        return ContactsModel.find(query)

    @staticmethod
    def find_all():
        """Find first :obj:`Disbursements` by given params
        Args:
            kwargs
        Returns:
            Disbursements
        """
        result = ContactsModel.objects().order_by('created_at').all()

        return result


class TemplateQuerySet:
    @staticmethod
    def find(query):
        return TemplateModel.find(query)

    @staticmethod
    def save_record(data):
        return TemplateModel.save_record(data)

    @staticmethod
    def update(record, data):
        return TemplateModel.update(record, data)


class DisbursementQuerySet:
    @staticmethod
    def save_record(data):
        result = DisbursementsModel.save_record(data)
        historical_data = data
        historical_data['disbursement_id'] = str(result.id)
        DisbursementHistoricalModel.save_record(historical_data)
        return format_mongo_object(result)

    @staticmethod
    def find(query):
        result = DisbursementsModel.find(query)
        return result

    @staticmethod
    def find_before_current(kwargs):
        """Find first :obj:`Disbursements` by given params
        Args:
            kwargs
        Returns:
            Disbursements
        """

        _ = [DisbursementStatus.COMPLETED.value,
             DisbursementStatus.PAID.value
             ]

        result = DisbursementsModel.objects(
            **kwargs,
            flow_state__in=_
        ).order_by('-created_at').first()

        return result

    @staticmethod
    def find_all(kwargs):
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
    def filter_records(query, fields_to_get={}):
        return DisbursementsModel.filter_records(query, fields_to_get)

    @staticmethod
    def find_order(query, order):
        return DisbursementsModel.find_order(query, order)

    @staticmethod
    def find_and_return_paginator(params_paginator, query):
        return DisbursementsModel.find_and_return_paginator(
            params_paginator,
            query
        )

    @staticmethod
    def update(record, data):
        data['updated_at'] = get_now()
        result = DisbursementsModel.update(record, data)
        historical_data = result.to_mongo()
        historical_data['disbursement_id'] = str(result.id)
        historical_data['updated_at'] = get_now()
        DisbursementHistoricalModel.save_record(historical_data)

        return result

    @staticmethod
    def save_meta(record, column, data):
        data['updated_at'] = get_now()
        result = DisbursementsModel.save_meta(record, column, data)
        historical_data = result.to_mongo()
        historical_data['disbursement_id'] = str(result.id)
        historical_data['updated_at'] = get_now()
        DisbursementHistoricalModel.save_record(historical_data)

        return result

    @staticmethod
    def delete_all(query, fields_to_get={}):
        return DisbursementsModel.delete_all(query, fields_to_get)


class CreditLinesQuerySet:
    @staticmethod
    def save_record(data):
        result = CreditLinesModel.save_record(data)
        historical_data = data
        historical_data['credit_line_id'] = str(result.id)
        CreditLinesHistoricalModel.save_record(historical_data)
        response = {
            'uid': str(result.uid)
        }
        return response

    @staticmethod
    def check_if_exist(query, states):
        return CreditLinesModel.check_if_exist(query, states)

    @staticmethod
    def get_by_line(query):
        return CreditLinesModel.get_by_line(query)

    @staticmethod
    def filter_records(query, fields_to_get={}):
        return CreditLinesModel.filter_records(query, fields_to_get)

    @staticmethod
    def states(state):
        return CreditLinesModel.states(state)

    @staticmethod
    def get_by_contact_and_line(query):
        return CreditLinesModel.get_by_contact_and_line(query)

    @staticmethod
    def get_by_contact(query):
        return CreditLinesModel.get_by_contact(query)

    @staticmethod
    def update(record, data):
        return CreditLinesModel.update(record, data)

    @staticmethod
    def update_multiples_by_uuid(list_uuid, data):
        for uuid in list_uuid:
            record = {
                "uuid": uuid
            }
            CreditLinesModel.update(record, data)

    @staticmethod
    def find(query):
        return CreditLinesModel.find(query)

    @staticmethod
    def find_all(query):
        return CreditLinesModel.find_all(query)

    @staticmethod
    def find_and_return_paginator(params_paginator, query):
        return CreditLinesModel.find_and_return_paginator(
            params_paginator,
            query
        )


class CreditLinesRequestQuerySet:
    @staticmethod
    def save_record(data):
        result = CreditLinesRequestModel.save_record(data)
        return result

    @staticmethod
    def update(record, data):
        return CreditLinesRequestModel.update(record, data)

    @staticmethod
    def find(query):
        return CreditLinesRequestModel.find(query)

    @staticmethod
    def find_and_return_paginator(params_paginator, query):
        return CreditLinesRequestModel.find_and_return_paginator(
            params_paginator,
            query
        )

    @staticmethod
    def filter_records(query, fields_to_get={}):
        return CreditLinesRequestModel.filter_records(query, fields_to_get)


class CreditRequestQuerySet:
    @staticmethod
    def get_credit_configuration(credit_line):
        credit_configuration = {}
        version_calculator = {}
        object_configuration = {}

        if CreditRequestModel.objects() and credit_line.credit_request_id:
            credit_request = CreditRequestModel.find({
                'code': credit_line.credit_request_id})
            object_configuration = credit_request.product_config

        if not object_configuration:
            product = ProductsModel.find({'uuid': credit_line.product_id})
            object_configuration = format_mongo_object(product)

        credit_configuration = object_configuration['calculator_config']['calculator_values']
        version_calculator = object_configuration['calculator_config'].get(
            "version_information", {})
        charges_prepaid = object_configuration['calculator_config'].get(
            "charges_prepaid", {})

        return {
            'constants': credit_configuration['constants'],
            'period': credit_configuration['period'],
            'output': credit_configuration['output'],
            'product': credit_configuration['product'],
            'payment': credit_configuration.get("payment", {}),
            'version_calculator': version_calculator,
            'charges_prepaid': charges_prepaid,
            'charges': object_configuration.get("charges", {})
        }

    @staticmethod
    def find(query):
        return CreditRequestModel.find(query)

    @staticmethod
    def save_data(data):
        return CreditRequestModel.save_data(data)

    @staticmethod
    def delete(query):
        return CreditRequestModel.delete(query)

    @staticmethod
    def find_all_codes(query):
        return CreditRequestModel.find_all_codes_by_query(query)

    @staticmethod
    def find_and_return_paginator(params_paginator, query, not_object=None):
        return CreditRequestModel.find_and_return_paginator(
            params_paginator,
            query,
            not_object
        )

    @staticmethod
    def update(record, data):
        result = CreditRequestModel.update(record, data)
        return result


class UpdateCreditRequestQuerySet:
    @staticmethod
    def save_record(data):
        result = UpdateCreditRequestModel.save_record(data)
        return result

    @staticmethod
    def find(query):
        return UpdateCreditRequestModel.find(query)

    @staticmethod
    def find_and_return_paginator(params_paginator, query, not_object=None):
        return UpdateCreditRequestModel.find_and_return_paginator(
            params_paginator,
            query,
            not_object
        )

    @staticmethod
    def update(record, data):
        data['updated_at'] = get_now()
        result = UpdateCreditRequestModel.update(record, data)
        return result


class PrepaidQuerySet:
    @staticmethod
    def find(query, date=None):
        record = PrepaidsModel.find(query, date)
        return record

    @staticmethod
    def save_record(data):
        return PrepaidsModel.save_record(data)

    @staticmethod
    def update(query, data):
        return PrepaidsModel.update(query, data)

    @staticmethod
    def delete_find(query):
        return PrepaidsModel.delete_find(query)

    @staticmethod
    def find_all():
        return PrepaidsModel.find_all()


class CompaniesQuerySet:
    @staticmethod
    def find(query, date=None):
        return CompaniesModel.find(query, date)

    @staticmethod
    def save_record(data):
        return CompaniesModel.save_record(data)

    @staticmethod
    def update(query, data):
        return CompaniesModel.update(query, data)


class ContactsModelQuerySet:
    @staticmethod
    def find(query):
        return ContactsModel.find(query)

    @staticmethod
    def save_record(data):
        return ContactsModel.save_record(data)

    @staticmethod
    def update(query, data):
        return ContactsModel.update(query, data)


# Products external
class ExternalProductsQuerySet:
    @staticmethod
    def save_record(data):
        return ExternalProducts.save_record(data)

    @staticmethod
    def find(query):
        return ExternalProducts.find(query)

    @staticmethod
    def find_all():
        return ExternalProducts.find_all()

    @staticmethod
    def find_all_query(query):
        return ExternalProducts.find_all_query(query)

    @staticmethod
    def update(query, data):
        return ExternalProducts.update(query, data)

    @staticmethod
    def update_all(query, data):
        return ExternalProducts.update_all(query, data)

# Products external


class ReverseModelQuerySet:
    @staticmethod
    def save_record(data):
        return ReverseModel.save_record(data)

    @staticmethod
    def find(query):
        return ReverseModel.find(query)

    @staticmethod
    def find_all():
        return ReverseModel.find_all()

    @staticmethod
    def find_all_query(query):
        return ReverseModel.find_all_query(query)

    @staticmethod
    def update(query, data):
        return ReverseModel.update(query, data)

# QuerySet Sql --------------------------------


class PaymentsQuerySet:
    @staticmethod
    def find(date, data, get_payment_delete=False):
        result = Payments.find(date, data, get_payment_delete)
        return result

    @staticmethod
    def find_first(data):
        result = Payments.find_first(data)
        return result

    @staticmethod
    def find_payments_by_disbursements_ids(request) -> dict:
        """
            Args:
            request:
                'params': {'perPage': '2', 'pageNumber': '1',
                    paid_at=[2019-10-11, 2020-9-12]
                    },
                    'contactId': '111', Optional
                    'disbursements_ids': [604]
            }
            Returns:
                dict:
                {
                    "payments": [{}],
                    "total_record": 15,
                    "total_pages": 1,
                    "per_page": 15,
                    "page_number": 1
                }
        """

        payments = Payments.find_payments_by_disbursements_ids(request)
        return payments

    @staticmethod
    def find_all(query, not_order=None, format=False):
        result = Payments.find_all(query, not_order, format)
        return result

    @staticmethod
    def payments_capital_sum(query):
        payments = Payments.find_all(query)
        return sum(float(item['capital']) for item in payments)

    @staticmethod
    def get_meta(path):
        return Payments.get_meta(path)

    @staticmethod
    def save_meta(query, column, data):
        result = Payments.save_meta(query, column, json.dumps(data))
        return result

    @staticmethod
    def update(query, data):
        result = Payments.update(query, data)
        return result

    @staticmethod
    def delete(query):
        result = Payments.delete(query)
        return result

    @staticmethod
    def get_duplicate_payments():
        result = Payments.get_duplicate_payments()
        return result

    @staticmethod
    def filter_records(query, fields_to_get={}, order=None):
        return Payments.filter_records(query, fields_to_get, order)


class CreditLineSqlQuerySet:
    @staticmethod
    def filter_records(query, fields_to_get={}):
        return CreditLines.filter_records(query, fields_to_get)

    @staticmethod
    def find(query, no_deleted=False):
        return CreditLines.find(query, no_deleted=False)


class ApplicationFreezesSqlQuerySet:
    @staticmethod
    def check_if_exist(query, date):
        return ApplicationFreezes.validate_exists(query, date)


class PaymentMethodsSqlQuerySet:
    @staticmethod
    def find(query):
        result = PaymentMethods.find(query)
        return result

    @staticmethod
    def return_all_data():
        result = PaymentMethods.return_all_data()
        return result


class PaymentRequestSqlQuerySet:
    @staticmethod
    def find(query, get_obj=None):
        result = PaymentRequest.find(query, get_obj)
        return result

    @staticmethod
    def save_meta(query, column, data):
        result = PaymentRequest.save_meta(query, column, json.dumps(data))
        return result

    @staticmethod
    def get_meta(query, column):
        result = PaymentRequest.get_meta(query, column)
        return json.loads(result)

    @staticmethod
    def save_record(query):
        result = PaymentRequest.save_record(query)
        return result

    @staticmethod
    def get_unprocessed_payments():
        result = PaymentRequest.get_unprocessed_payments()
        return result

    @staticmethod
    def update(query, data):
        result = PaymentRequest.update(query, data)
        return result

    @staticmethod
    def delete(query):
        result = PaymentRequest.delete(query)
        return result

    @staticmethod
    def find_all_by_query(query):
        result = PaymentRequest.find_all_by_query(query)
        return result

    @staticmethod
    def find_all_by_query_date(query):
        result = PaymentRequest.find_all_by_query_date(query)
        return result

    @staticmethod
    def execute_query(query):
        result = PaymentRequest.execute_query(query)
        return result


class PaymentsReturnQuerySet:
    @staticmethod
    def find(query):
        return PaymentReturns.find(query)

    @staticmethod
    def find_all(query, not_order=None):
        return PaymentReturns.find_all(query, not_order)

    @staticmethod
    def update(query, data):
        return PaymentReturns.update(query, data)


class PaymentTypeSqlQuerySet:
    @staticmethod
    def find(query):
        result = PaymentType.find(query)
        return result


class TmpDataQuerySet:
    @staticmethod
    def save_record(data):
        result = TmpData.save_record(data)
        return result

    @staticmethod
    def get_record(data):
        result = TmpData.find(data)
        return result

    @staticmethod
    def delete_record(data):
        TmpData.delete(data)

    @staticmethod
    def find_by_aggregate(pipeline):
        return TmpData.objects.aggregate(*pipeline)

    @staticmethod
    def find_nested(kwargs):
        """Find first :obj:`Disbursements` by given params
        Args:
            kwargs
        Returns:
            Disbursements
        """
        result = TmpData._get_collection().find(kwargs)
        records = [record["data"] for record in result]
        return records


class TmpDataLinesPublishQuerySet:
    @staticmethod
    def save_record(data):
        result = TmpDataLinesPublish.save_record(data)
        return result


class CreditLinesArrearQuerySet:
    @staticmethod
    def save_record(data):
        return CreditLinesArrearModel.save_record(data)

    @staticmethod
    def find(query):
        return CreditLinesArrearModel.find(query)

    @staticmethod
    def update(query, data):
        return CreditLinesArrearModel.update(query, data)


class StorePreviusDataQuerySet:

    @staticmethod
    def save_record(data):
        return StorePreviusData.save_record(data)

    @staticmethod
    def find(data):
        return StorePreviusData.find(data)


class ReleaseCapitalQuerySet:
    @staticmethod
    def save_record(data):
        result = ReleaseCapital.save_record(data)
        return result

    @staticmethod
    def find(query):
        return ReleaseCapital.find(query)

    @staticmethod
    def find_all(query):
        return ReleaseCapital.find_all(query)

    @staticmethod
    def update(query, data):
        return ReleaseCapital.update(query, data)


class TrackingQuerySet:
    @staticmethod
    def save_record(data):
        return TrackingModel.save_record(data)


class ClientCloseToArrearQuerySet:
    @staticmethod
    def save_record(data):
        return ClientCloseToArrear.save_record(data)

    @staticmethod
    def find(query):
        return ClientCloseToArrear.find(query)

    @staticmethod
    def update(query, data):
        return ClientCloseToArrear.update(query, data)
