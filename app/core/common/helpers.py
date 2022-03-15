from uuid import UUID
from bson.objectid import ObjectId
from app.core.common.exceptions import NameOfHtmlNotFound
from app.core.common.render_template import RenderTemplate
from app.core.common.infraestructure.product_process import ProductProcess
from app.core.common.infraestructure.queryset import (
    ContactQuerySet,
    DisbursementQuerySet
)
from app.core.common.exceptions import (
    ProductNotFound,
    DisbursementNotFound,
    ContactNotFound
)


def get_base_records(params) -> tuple:
    """
    Args:
        params (dict): Example
            ::
                {
                    'contactId': {}
                    'productId': {}
                    'disbursedId': {}
                }

    Returns:
        (contact, product, disbursement) or error not found
    """
    contact = None
    product = None
    disbursement = None

    if 'contactId' in params:
        contact_id = params['contactId']
        if validate_uuid4(contact_id):
            key = 'uuid'
        elif ObjectId.is_valid(params['contactId']):
            key = 'id'
            contact_id = ObjectId(params['contactId'])
        else:
            key = 'document'
            contact_id = str(contact_id)

        contact = ContactQuerySet.find({key: contact_id})
        if not contact:
            raise ContactNotFound
        contact['id'] = str(contact['id'])

    if 'productId' in params:
        product_id = str(params['productId'])
        key = 'uuid' if validate_uuid4(product_id) else 'uid'
        product = ProductProcess.find_or_get_from_api({key: product_id})

        if not product:
            raise ProductNotFound

    if 'disbursedId' in params:
        disbursed_id = str(params['disbursedId'])
        key = 'uuid' if validate_uuid4(disbursed_id) else 'uid'
        disbursement = DisbursementQuerySet.find({key: disbursed_id})
        if not disbursement:
            raise DisbursementNotFound

    return (contact, product, disbursement)


def validate_uuid4(uuid_string):
    try:
        UUID(uuid_string, version=4)
    except ValueError:
        return False
    return True


def validate_keys_in_dict(dictionary, list_keys, format_data=False, optional_keys=[]):
    erros = []
    data = {}

    for key in list_keys:
        if key not in dictionary:
            erros.append(key)

        elif format_data:
            data[key] = dictionary[key]

    for key in optional_keys:
        if key in dictionary:
            data[key] = dictionary[key]

    return erros, data


def html_to_pdf(
        data: dict = {},
        name_template: str = None,
        name_html: str = "default_html.pdf",
        name_pdf: str = "default_pdf.pdf",
        pdf_in_base64: bool = False):

    """
    Args:
        data: {},
        name_template: "my_html.html",
        name_pdf: "my_pdf.pdf",
        return_base64: False
    Returns:

    """
    if not name_template:
        raise NameOfHtmlNotFound

    render = RenderTemplate(name_template)
    render.render_template(data)
    render.save_as_html(name_html)
    render.html_to_pdf(name_pdf)

    if pdf_in_base64:
        return render.pdf_to_base64()

    return True
