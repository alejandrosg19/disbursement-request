from app.core.common.infraestructure.queryset import *
from app.core.common.exceptions import *
import re

def get_base_records(params):
    is_uuid = "[a-f0-9]{8}\-[a-f0-9]{4}\-[a-f0-9]{4}\-[a-f0-9]{4}\-[a-f0-9]{12}"
    contact = None
    product = None
    disbursement = None
    if 'contactId' in params:
        contact_id = str(params.get('contactId'))
        key = 'uuid' if re.match(is_uuid, contact_id) else 'doc_nro'
        contact = ContactQuerySet.find({key: contact_id})
        if contact is None:
            raise ContactNotFound
    
    if 'productId' in params:
        product_id = str(params.get('productId'))
        key = 'uuid' if re.match(is_uuid, product_id) else 'uid'
        product = ProductsQuerySet.find({key: product_id})
        if product is None:
            raise ProductNotFound.message

    if 'disbursedId' in params:
        disbursed_id = str(params.get('disbursedId'))
        key = 'uuid' if re.match(is_uuid, disbursed_id) else 'id'
        disbursement = DisbursementQuerySet.find({key: disbursed_id})
        if disbursement is None:
            raise DisbursementNotFound.message

    return (contact, product, disbursement)