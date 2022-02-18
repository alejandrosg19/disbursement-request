import json
import logging
import traceback
from celery import shared_task
from datetime import timedelta
from operator import itemgetter
from bson.objectid import ObjectId
from app.core.common.enums import DisbursementStatus
from app.core.common.helpers import get_base_records
from sentry_sdk import capture_message, configure_scope
from app.core.common.exceptions import CreditLineNotFound
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.utils import parse_date, get_now, format_mongo_object
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.infraestructure.queryset import (
    DisbursementQuerySet,
    CreditLinesQuerySet,
    CreditRequestQuerySet
)
from app.core.common.models.mongo import (
    DisbursementsModel,
    CreditLinesModel,
    ProductsModel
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
        "flow_state": DisbursementStatus.DISBURSED.value,
        "quotas.is_late": None
    },
        {
            "credit_line_id": 1,
            "_id": 0
    })
    credit_lines = [ObjectId(quota["credit_line_id"])
                    for quota in disbursements]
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
    if credit_lines:
        CreditLinesModel._get_collection().update_many(
            {"_id": {"$in": credit_lines}},
            {"$set": {"is_blocked": True, 'updated_at': get_now()}}
        )

    return quota_info._UpdateResult__raw_result


@shared_task
def generate_extract_information_by_products() -> dict:
    products = ProductsModel._get_collection().find({
        "is_active": True,
        "is_current": True,
        "days_before_billing": {"$exists": True}
    },
        {
            "days_before_billing": 1,
            "_id": 0
    })
    days_before_billing = [
        int(product["days_before_billing"]) for product in products]

    generate_extract_information.delay(
        days_before_billing=days_before_billing
    )


@shared_task
def generate_extract_information(**kwargs: dict) -> dict:
    """[Find all the Quotas that are in arrears as of yesterday]

    Returns:
        {
            'updatedExisting': True
        }
    """
    days_before_billing = kwargs.get("days_before_billing", [])

    # Delete repeat
    days_before_billing = list({
        day: day for day in days_before_billing
    })
    for day_before_billing in days_before_billing:
        days = str(
            parse_date(get_now(False), False) + timedelta(
                days=int(day_before_billing))
        )
        # GET credit_lines to update before update is_late
        disbursements = DisbursementsModel._get_collection().find({
            "quotas.payment_date": days,
            "quotas.is_late": None
        },
            {
                "credit_line_id": 1,
                "_id": 0
        })
        # Get credit_lines ------------------------------------------------
        credit_lines_list = [quota["credit_line_id"]
                             for quota in disbursements]
        # Delete repeat
        credit_lines = list({
            credit_line: credit_line for credit_line in credit_lines_list
        })

        disbursed_query = {}
        disbursed_query['is_active'] = True

        for credit_line in credit_lines:
            disbursed_query["credit_line_id"] = credit_line
            build_and_send_extract_information.delay(
                credit_line_id=credit_line,
                disbursed_query=disbursed_query,
                with_calculations=True
            )


@shared_task(
    autoretry_for=(RuntimeError,),
    default_retry_delay=60,
    retry_kwargs={'max_retries': 3}
)
def build_and_send_extract_information(**kwargs: dict) -> dict:
    params = {'perPage': '100', 'pageNumber': '1'}
    disbursed_query = kwargs.get("disbursed_query", {})
    credit_line_id = kwargs.get("credit_line_id", None)
    info_disbursements = DisbursementQuerySet.find_and_return_paginator(
        params,
        disbursed_query
    )
    credit_line = CreditLinesQuerySet.find({
        "id": ObjectId(credit_line_id)
    })
    if not credit_line:
        raise CreditLineNotFound

    contact, product, _ = get_base_records({
        "contactId": credit_line.contact_id,
        "productId": credit_line.product_id
    })
    disbursements = DisbursementHandler.add_additional_information(
        info_disbursements=info_disbursements,
        product=product,
        with_calculations=True,
        contact=contact
    )
    disbursements.pop("pagination", None)
    if disbursements.get("disbursements", []):

        disbursements["generation_date"] = str(
            parse_date(get_now(False), False))

        disbursements["product_information"] = disbursements.get(
            "disbursements", {})[0].get("disbursement").pop(
                "calculator_config", {}).get("product", {})

        disbursements["credit_information"] = {}
        disbursements["credit_information"] = format_mongo_object(
            credit_line)

        credit_request = format_mongo_object(CreditRequestQuerySet.find(
            {'code': credit_line.credit_request_id}))

        contact = credit_request.get("contact", {})
        disbursements["contact_information"] = contact

    for disbursement in disbursements.get("disbursements", []):
        disbursement["quotas_paid"] = []  # TODO
        disbursement.get("disbursement", {}).pop(
            "calculator_config", {})
        disbursement.pop("paymentsDone", None)
        disbursement.pop("chargesBeingCharged", None)
    # TODO Send info


@shared_task
def update_days_lates() -> dict:
    """[Update days lates]

    Returns:
        None
    """
    disbursements = DisbursementsModel._get_collection().find({
        "flow_state": DisbursementStatus.DISBURSED.value,
        "quotas.is_late": 1
    }, {
        "_id": 1,
        "quotas": 1
    })

    # Update days_late ---------------------------------------------------
    date_now = parse_date(get_now(False), False)
    for disbursement in disbursements:
        quotas = disbursement.get("quotas", [])
        quotas_late = [quota for quota in quotas if quota['is_late'] == 1]

        if quotas_late:
            first_quota = sorted(quotas_late,
                                 key=itemgetter('quota_number'))[0]
            first_quota_payment_day = first_quota.get("payment_date", None)

            if first_quota_payment_day:
                first_quota_payment_day = parse_date(
                    first_quota_payment_day, False)
                days_late = date_now - first_quota_payment_day
                record = {
                    'id': disbursement["_id"]
                }
                data_to_update = {
                    'days_late': days_late.days
                }
                DisbursementQuerySet.update(record, data_to_update)


@shared_task
def notify_disbursements_in_arrears() -> dict:
    query = {
        'days_late__gt': 0
    }

    disbursements = DisbursementQuerySet.find_all(query)
    disbursements_in_arrears = []

    for app in disbursements:
        app = format_mongo_object(app)

        contact, product, _ = get_base_records({
            'contactId': app.get("contact_id"),
            'productId': app.get("product_id")
        })
        product = format_mongo_object(product)

        disbursement_information = {
            "uid": app.get("uid", ""),
            "uuid": app.get("uuid", ""),
            "start_date": app.get("plan_start_date", "").split(" ")[0],
            "principal": app.get("principal", ""),
            "days_late": app.get("days_late", ""),
            "product_uuid": product.get("uuid", ""),
            "product_name": product.get("name", ""),
            "status": app.get("flow_state"),
            "customer": {
                "name": contact.get("name", ""),
                "document": contact.get("document", ""),
                "email": contact.get("email", ""),
                "phone": contact.get("phone", "")
            }
        }

        disbursements_in_arrears.append(disbursement_information)

    # TODO Scheck source to send data
    try:
        EventBridgeServiceProvider.put_events(
            source='comunications.aliatu.email.template',
            detailType='email_information',
            detail=json.dumps(disbursements_in_arrears)
        )
    except Exception as e:
        error = 'Error when notifying delinquent disbursements {}'.format(
            e)
        with configure_scope() as scope:
            scope.set_extra('errors', str(error))
            scope.set_extra('backtrace', traceback.format_exc())
            scope.set_extra('data send', str(disbursements_in_arrears))
            capture_message(e)
            logging.error(str(error))
