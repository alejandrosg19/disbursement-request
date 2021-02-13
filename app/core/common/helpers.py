import re
from app.core.common.infraestructure.queryset import (
    ContactQuerySet,
    ProductsQuerySet,
    DisbursementQuerySet
)
from app.core.common.exceptions import (
    ProductNotFound,
    DisbursementNotFound,
    ContactNotFound
)
IS_UUID = "[a-f0-9]{8}\-[a-f0-9]{4}\-[a-f0-9]{4}\-[a-f0-9]{4}\-[a-f0-9]{12}"


def get_base_records(params):
    contact = None
    product = None
    disbursement = None

    if 'contactId' in params:
        contact_id = str(params['contactId'])
        key = 'uuid' if re.match(is_uuid, contact_id) else 'doc_nro'
        contact = ContactQuerySet.find({key: contact_id})
        if not contact:
            raise ContactNotFound

    if 'productId' in params:
        product_id = str(params['productId'])
        key = 'uuid' if re.match(IS_UUID, product_id) else 'uid'
        product = ProductsQuerySet.find({key: product_id})
        if not product:
            raise ProductNotFound

    if 'disbursedId' in params:
        disbursed_id = str(params['disbursedId'])
        key = 'uuid' if re.match(IS_UUID, disbursed_id) else 'id'
        disbursement = DisbursementQuerySet.find({key: disbursed_id})
        if not disbursement:
            raise DisbursementNotFound

    return (contact, product, disbursement)
