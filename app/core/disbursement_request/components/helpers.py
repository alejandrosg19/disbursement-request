from app.core.common.utils import format_mongo_object
from app.core.common.helpers import get_base_records
from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    CreditLinesQuerySet
)


def get_context_by_disbursement(disbursement: object or dict):
    """_summary_

    Args:
        disbursement (objectordict): _description_

    Returns:
        _type_: _description_
    """
    disbursement_context = (disbursement if isinstance(
        disbursement, dict) else format_mongo_object(disbursement))

    if not disbursement_context:
        return

    contact, product, _ = get_base_records({
        'productId': disbursement_context.get("product_id", {}),
        'contactId': disbursement_context.get("contact_id", {})
    })
    credit_line = CreditLinesQuerySet.find({
        "id": disbursement_context["credit_line_id"]
    })
    credit_request = CreditRequestQuerySet.find({
        "code": credit_line["credit_request_id"]
    })

    return {
        "product": format_mongo_object(product),
        "disbursement": disbursement_context,
        "credit_request": format_mongo_object(credit_request),
        "credit_line": format_mongo_object(credit_line),
        "contact": format_mongo_object(contact)
    }
