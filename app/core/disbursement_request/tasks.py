from datetime import timedelta
from celery import shared_task

from app.core.common.utils import parse_date, get_now
from app.core.common.models.mongo import DisbursementsModel


@shared_task
def check_late_quotas() -> dict:
    """[Find all the Quotas that are in arrears as of yesterday]

    Returns:
        {
            'n': 2,
            'nModified': 0,
            'ok': 1.0,
            'updatedExisting': True
        }
            
    """

    yesterday = str(
        parse_date(get_now(False), False) - timedelta(days=1)
    )

    array_filters = {
        "quota.payment_date": yesterday,
        "quota.is_late": None
    }

    quota_info = DisbursementsModel._get_collection().update_many(
        {},
        {"$set": {
            "quotas.$[quota].is_late": 1
        }},
        array_filters=[array_filters]
    )

    return quota_info._UpdateResult__raw_result
