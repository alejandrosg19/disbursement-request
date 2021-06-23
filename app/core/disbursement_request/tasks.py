from datetime import timedelta
from bson.objectid import ObjectId

from celery import shared_task

from app.core.common.utils import parse_date, get_now
from app.core.common.models.mongo import (
    DisbursementsModel, CreditLinesModel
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
    # 1 Update quotas ----------------------------------------------------------
    array_filters = {
        "quota.payment_date": yesterday,
        "quota.is_late": None
    }

    # GET credit_lines to update before update is_late
    disbursements = DisbursementsModel._get_collection().find({
        "quotas.payment_date": yesterday,
        "quotas.is_late": None
    },
        {
            "credit_line_id": 1,
            "_id": 0
    }
    )

    quota_info = DisbursementsModel._get_collection().update_many(
        {},
        {"$set": {"quotas.$[quota].is_late": 1}},
        array_filters=[array_filters]
    )

    # 2 Update credit_lines ----------------------------------------------------
    credit_lines = [ObjectId(quota["credit_line_id"])
                    for quota in disbursements]

    if credit_lines:
        CreditLinesModel._get_collection().update_many(
            {"_id": {"$in": credit_lines}},
            {"$set": {"is_blocked": True, 'updated_at': get_now()}}
        )

    return quota_info._UpdateResult__raw_result
