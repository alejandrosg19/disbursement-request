from datetime import timedelta
from bson.objectid import ObjectId

from celery import shared_task
from app.core.common.helpers import get_base_records

from app.core.common.utils import parse_date, get_now
from app.core.common.models.mongo import (
    DisbursementsModel, CreditLinesModel
)
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    CreditLinesQuerySet
)


@shared_task
def check_late_quotas() -> dict:
    """[Find all the Quotas that are in arrears as of yesterday]

    Returns:
        {
            'n': 2,
            'nModified': 2,
            'ok': 1.0,
            'updatedExisting': True
        }
    """

    yesterday = str(
        parse_date(get_now(False), False) - timedelta(days=1)
    )

    # GET credit_lines to update before update is_late
    disbursements = DisbursementsModel._get_collection().find({
        "quotas.payment_date": yesterday,
        "quotas.is_late": None
    },
        {
            "credit_line_id": 1,
            "_id": 0
    })

    # 1 Update quotas ------------------------------------------------------
    array_filters = {
        "quota.payment_date": yesterday,
        "quota.is_late": None
    }

    quota_info = DisbursementsModel._get_collection().update_many(
        {},
        {"$set": {"quotas.$[quota].is_late": 1}},
        array_filters=[array_filters]
    )

    # 2 Update credit_lines ------------------------------------------------
    credit_lines = [ObjectId(quota["credit_line_id"])
                    for quota in disbursements]

    if credit_lines:
        CreditLinesModel._get_collection().update_many(
            {"_id": {"$in": credit_lines}},
            {"$set": {"is_blocked": True, 'updated_at': get_now()}}
        )

    return quota_info._UpdateResult__raw_result


@shared_task
def generate_extract_information(days_before_billing: int) -> dict:
    """[Find all the Quotas that are in arrears as of yesterday]

    Returns:
        {
            'n': 2,
            'nModified': 2,
            'ok': 1.0,
            'updatedExisting': True
        }
    """
    days_before_billing = str(
        parse_date(get_now(False), False) + timedelta(
            days=int(days_before_billing))
    )

    # GET credit_lines to update before update is_late
    disbursements = DisbursementsModel._get_collection().find({
        "quotas.payment_date": days_before_billing,
        "quotas.is_late": None
    },
        {
            "credit_line_id": 1,
            "_id": 0
    })
    # Get credit_lines ------------------------------------------------
    credit_lines_list = [quota["credit_line_id"]for quota in disbursements]
    # Delete repeat
    credit_lines = list({
        credit_line: credit_line for credit_line in credit_lines_list
    })

    disbursed_query = {}
    disbursed_query['is_active'] = True

    params = {'perPage': '1', 'pageNumber': '100'}
    for credit_line in credit_lines:

        disbursed_query["credit_line_id"] = credit_line
        info_disbursements = DisbursementQuerySet.find_and_return_paginator(
            params,
            disbursed_query
        )
        # TODO validate IF only send disbursement that
        # contains a a lest one couta to pay with payment_date==days_before_billing
        build_and_send_extract_information.delay(
            credit_line_id=credit_line,
            info_disbursements=info_disbursements,
            with_calculations=True
        )


# retry?
@shared_task
def build_and_send_extract_information(*kwargs: dict) -> dict:
    credit_line_id = kwargs.get("credit_line_id", None)
    info_disbursements = kwargs.get("info_disbursements", None)
    credit_line = CreditLinesQuerySet.find({
        "id": ObjectId(credit_line_id)
    })

    contact, product, _ = get_base_records({
        "contactId": credit_line.contact_id,
        "productId": credit_line.product_id
    })

    info_disbursements = DisbursementHandler.add_additional_information(
        info_disbursements=info_disbursements,
        product=product,
        with_calculations=True,
        contact=contact
    )
    for disbursement in info_disbursements.get("disbursements", []):
        # Add Creid information
        disbursement["Credit_informationn"] = 1
        print(disbursement)
        pass
