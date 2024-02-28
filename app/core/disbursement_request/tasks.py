import json
import openpyxl
from config.settings import AWS
from os import environ
from celery import shared_task
from datetime import timedelta, datetime
from operator import itemgetter
from bson.objectid import ObjectId
from config import settings, logger, redis
from app.core.common.services import StpApi
from app.core.common.utils import bytes_to_json
from app.core.common.enums import ReferenceTypes
from app.core.common.services import MsExtractsApi
from app.core.common.helpers import get_base_records
from app.core.common.exceptions import CreditLineNotFound
from app.core.common.models.mongo import DisbursementsModel
from app.core.common.calculate_process import CalculateProcess
from app.core.products.purchase.process import PurchaseProcess
from app.core.disbursement_request.helpers import get_quotas_late
from app.core.payments.event_notification import EventNotification
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.common.infraestructure.s3_service_provider import S3ServiceProvider
from app.core.disbursement_request.cron_task import NotifyApplicationsCloseToLateOrAfter
from app.core.disbursement_request.handlers_errors import handle_exceptions_credit_arrears
from app.core.common.enums import (
    CreditLinesArrearTypes,
    DisbursementStatus,
    NotifyTemplatesName
)
from app.core.common.utils import (
    add_or_substract_time,
    meta_date,
    parse_date,
    format_mongo_object,
    get_now,
    info_dates_extract,
    info_dates_extract_product
)
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)
from app.core.common.infraestructure.queryset import (
    ClientCloseToArrearQuerySet,
    DisbursementQuerySet,
    CreditLinesQuerySet,
    CreditRequestQuerySet,
    PrepaidQuerySet,
    ProductsQuerySet,
    CreditLinesArrearQuerySet,
    PaymentsQuerySet,
    TmpDataQuerySet,
    ContactQuerySet,
    TemplateQuerySet
)

GENERAL_STRING_FORMATTING = "{}-{}"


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
    # 1 Update quotas ------------------------------------------------------
    query_combined = {
        "flow_state": DisbursementStatus.DISBURSED.value,
        "is_active": True,
        "$or": [
            {
                "quotas": {
                    "$elemMatch": {
                        "payment_date": {"$lte": yesterday},
                        "is_late": {"$in": [None, 1]},
                        "expire_date": {"$exists": False}
                    }
                }
            },
            {
                "quotas": {
                    "$elemMatch": {
                        "is_late": {"$in": [None, 1]},
                        "expire_date": {"$lte": yesterday}
                    }
                }
            }
        ]
    }
    disbursements_without_expire = DisbursementsModel._get_collection(
    ).find(query_combined)

    credit_lines = [app["credit_line_id"]
                    for app in disbursements_without_expire]
    credit_lines = set(credit_lines)
    # 1 Update quotas ------------------------------------------------------
    array_filters_combined = {
        "$or": [
            {
                "quota.payment_date": {"$lte": yesterday},
                "quota.is_late": None,
                "quota.expire_date": {"$exists": False}
            },
            {
                "quota.is_late": None,
                "quota.expire_date": {"$lte": yesterday}
            }
        ]
    }
    quota_info = DisbursementsModel._get_collection().update_many(
        {
            "flow_state": DisbursementStatus.DISBURSED.value,
            "is_active": True
        },
        {"$set": {"quotas.$[quota].is_late": 1}},
        array_filters=[array_filters_combined]
    )
    # 2 Update credit_lines ------------------------------------------------
    logger.info(f"Credit lines to block:: {credit_lines}")
    if credit_lines:
        for credit_line in credit_lines:
            logger.info(f"Line to block: {credit_line}")
            query_credit_line = {
                "id": ObjectId(credit_line)
            }
            CreditLinesQuerySet.update(record=query_credit_line, data={
                "is_blocked": True,
                "updated_at": get_now()
            })
    return quota_info._UpdateResult__raw_result


@shared_task
def generate_extract_information_by_product() -> dict:
    """_summary_
    Args:
        date_from (str): AAAA-MM-DD
        date_to (str): AAAA-MM-DD
    Returns:
    """
    if not environ.get('MS_EXTRACTS_URL', None):
        return {}

    actual_day = int(get_now(True).split("-")[2])
    products = ProductsQuerySet.find_all_query({
        "extract_generation_configuration__extract_generation_cut_by_product": True,
        "extract_generation_configuration__extract_generation_cut_day": actual_day
    })
    if not products:
        return {'msg': "Not product info for extract"}

    list_products = [product["uuid"] for product in products]

    query = {
        "product_id__in": list_products,
        "is_active": True
    }
    credit_lines = CreditLinesQuerySet.find_all(query)

    logger.info(
        "Generando extracto del dia {} para {} Credit lines basado en: {}".format(
            actual_day,
            len(credit_lines),
            query
        )
    )

    if not credit_lines:
        return {'msg': "Not credit info for extract"}
    date_to, date_from, period = info_dates_extract_product()
    credit_lines = [str(credit_line.id) for credit_line in credit_lines]

    for credit_line in credit_lines:
        build_and_send_extract_information.delay(
            credit_line_id=credit_line,
            date_from=date_from,
            date_to=date_to,
            period=period
        )


@shared_task
def generate_extract_information_by_client() -> dict:
    """_summary_
    Args:
        date_from (str): AAAA-MM-DD
        date_to (str): AAAA-MM-DD

    Returns:
    """
    if not environ.get('MS_EXTRACTS_URL', None):
        return {}

    products = ProductsQuerySet.find_all_query({
        "extract_generation_configuration__extract_generation_cut_by_product": False,
    })
    if not products:
        return {'msg': "Not product info for extract"}

    list_products = [product["uuid"] for product in products]
    query = {
        "product_id__in": list_products,
        "is_active": True
    }
    credit_lines = CreditLinesQuerySet.find_all(query)
    actual_date = get_now(True)

    lines_to_generate_extract = []
    for credit_line in credit_lines:
        disbursments = DisbursementQuerySet.find_all({
            "credit_line_id": str(credit_line.id),
            "flow_state": DisbursementStatus.DISBURSED.value
        })
        if not disbursments:
            continue

        oldest_disbursement = disbursments[0]
        quotas = getattr(oldest_disbursement, 'quotas', [])
        if not quotas:
            continue

        generate_extract = list(
            filter(lambda quota: quota['payment_date'] == actual_date, quotas))
        if generate_extract:
            lines_to_generate_extract.append(str(credit_line.id))

    date_to, date_from, period = info_dates_extract()
    logger.info(
        "Generando extracto del dia {} para {} Credit lines".format(
            actual_date,
            len(lines_to_generate_extract)
        )
    )
    for credit_line in lines_to_generate_extract:
        build_and_send_extract_information.delay(
            credit_line_id=credit_line,
            date_from=date_from,
            date_to=date_to,
            period=period
        )


@shared_task()
def build_and_send_extract_information(**kwargs: dict) -> dict:
    credit_line_id = kwargs.get("credit_line_id", None)
    date_from = kwargs.get("date_from", "")
    date_to = kwargs.get("date_to", "")
    period = kwargs.get("period", "")

    credit_line = CreditLinesQuerySet.find({
        "id": ObjectId(credit_line_id)
    })
    if not credit_line:
        raise CreditLineNotFound

    params = {
        "contactId": credit_line.contact_id,
        "productId": credit_line.product_id,
        "perPage": 40,
        "flow_state__in": [
            DisbursementStatus.DISBURSED.value
        ]
    }
    disbursements = DisbursementHandler.get_disbursement(params)
    date = "N/A"
    resumen = disbursements.get("resume", {})
    info_disbursemnts = disbursements.get("disbursements", [])
    amounts_to_pay = {}
    if info_disbursemnts:
        date = info_disbursemnts[
            0].get("todayToPay", {}).get("date")

        for disbursment in info_disbursemnts:
            uid = disbursment.get("disbursement", {}).get("uid", 0)
            amounts_to_pay[uid] = disbursment.get("todayToPay", {})

    resumen["date"] = date
    contact, product, _ = get_base_records({
        "contactId": credit_line.contact_id,
        "productId": credit_line.product_id
    })

    credit_request = format_mongo_object(CreditRequestQuerySet.find(
        {'code': credit_line.credit_request_id}))

    query_transactions = {
        "perPage": 100,
        "get_active_disbursement": True,
        "contact_id": credit_line.contact_id,
        "credit_line_uid": credit_line.uid,
        "date_from": date_from,
        "date_to": date_to,
        "disbursement_state": "{}".format(
            DisbursementStatus.DISBURSED.value
        ),
        "type_transactions": "payment,disbursement"

    }
    transactions_info = DisbursementHandler.get_transactions_by_client(
        query_transactions)
    transactions = transactions_info.get("transactions", {})
    if transactions:
        for _, transaction_list in transactions.items():
            for transaction in transaction_list:
                if transaction.get("type", None) == "disbursement":
                    transaction["balance"] = ""
                    transaction["balance"] = amounts_to_pay.get(
                        transaction["uid"], {}).get("total", 0)
                    transaction["info_pay"] = amounts_to_pay.get(
                        transaction["uid"], {})

    stp_account = ""
    stp_info = StpApi.get_stp_account(contact.get("document", None))
    if stp_info:
        stp_account = stp_info.get("number", "")

    product_info = format_mongo_object(
        product,
        items_to_exclude=["disbursement",
                          "frontend",
                          "transitions",
                          "simulator"])
    info_return = {}
    info_return["resumen"] = resumen
    info_return["stp"] = stp_account
    info_return["period"] = period
    info_return["period_from"] = date_from
    info_return["period_to"] = date_to
    info_return["transactions"] = transactions
    info_return["product_information"] = product_info
    info_return["credit_information"] = format_mongo_object(
        credit_line)
    contact_info = credit_request.get("contact", {})
    info_return["contact_information"] = contact_info
    info_return["contact_information"].update(contact)

    query = {
        "contact_id": credit_line.contact_id,
        "product_id": credit_line.product_id,
        "flow_state__in": [
            DisbursementStatus.DISBURSED.value,
            DisbursementStatus.PAID.value
        ]
    }
    info_return["credit_information"][
        "total_disbursements"] = len(
            DisbursementQuerySet.find_all(query))
    MsExtractsApi.save_extract(info_return)


@shared_task
def update_days_lates() -> dict:
    """[Update days lates]

    Returns:
        None
    """
    disbursements = DisbursementsModel._get_collection().find({
        "flow_state": DisbursementStatus.DISBURSED.value,
        "quotas.is_late": 1,
        "is_active": True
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
                # Notify Blling arrears
                if days_late.days == 1:
                    last_quota = sorted(quotas_late,
                                        key=itemgetter('quota_number'))[-1]

                    disbursement = DisbursementQuerySet \
                        .find({'id': disbursement["_id"]})

                    EventNotification.notify_billing_quota_paid_or_arrears(
                        disbursement=disbursement,
                        last_payments=last_quota,
                        reference_type=ReferenceTypes.CREDIT_ARREARS
                    )

                    # this event will be called on demand from admin
                    # EventNotification.notify_billing_credit_note(
                    #     disbursement=disbursement,
                    #     last_payments=None,
                    #     reference_type=ReferenceTypes.CREDIT_ARREARS
                    # )


@shared_task
def notify_disbursements_in_arrears() -> dict:
    logger.info("runining notify_disbursements_in_arrears")
    source = environ.get('SOURCE_NOTIFICATION_LATE_DISBURSEMENTS', None)
    if not source:
        logger.info(f"Source value for disbursements in arrears is: {source}")
        return {}

    process_id = "{}-{}".format(
        'process_credit_lines_arrears',
        get_now(True)
    )
    redis.set(
        process_id,
        str({"process_init": get_now(), "process_end": ""}),
        ex=3600
    )
    credit_line_ids = DisbursementQuerySet.filter_records(
        {'days_late__gt': 0,
         'is_active': True,
         'flow_state': DisbursementStatus.DISBURSED.value},
        {'credit_line_id'})

    set_ids = set([list(dict_id.values())[0] for dict_id in credit_line_ids])
    logger.info(f"Logging {len(set_ids)} set_ids")

    today = parse_date(get_now(False), False)
    for line_id in set_ids:
        data_to_save = {}

        exist_credit_line_arrear = CreditLinesArrearQuerySet.find({
            "date_calculate": today,
            "credit_line_id": line_id,
        })
        if exist_credit_line_arrear:
            continue

        data_to_save["date_calculate"] = today
        data_to_save["credit_line_id"] = line_id
        data_to_save["status"] = CreditLinesArrearTypes.PENDING.value
        process_id = CreditLinesArrearQuerySet.save_record(data_to_save)
        process_disbursements_in_arrears.delay({
            "line_id": line_id,
            "process_id": str(process_id.id)
        })


@shared_task
def verify_notify_disbursements_in_arrears() -> dict:
    pending_credit_line_arrear = CreditLinesArrearQuerySet.find({
        "status__in": [
            CreditLinesArrearTypes.PENDING.value,
            CreditLinesArrearTypes.ERROR.value],
        "published": False,
        "created__gte": get_now(True),
        "created__lt": meta_date(add_or_substract_time(
            parse_date(get_now()), {"days": 1}, "sum"), True),
        "retries__lt": 5
    })

    process_id = "{}-{}".format(
        'process_credit_lines_arrears',
        get_now(True)
    )

    if not pending_credit_line_arrear and redis.get(process_id):
        capturated_time = bytes_to_json(redis.get(process_id))
        capturated_time['process_end'] = get_now()
        capturated_time['report_slug'] = environ.get('SOURCE_SEND_EVENT_LAMBDA', '')
        redis.delete(process_id)

        EventBridgeServiceProvider.put_events(
            source=capturated_time['report_slug'],
            detail_type='communications',
            detail=json.dumps(capturated_time)
        )
        msg_log = 'Sent event of credit lines arrears, data to sent: {}'.format(
            capturated_time
        )
        logger.info(msg_log)
        return

    for credit_line_arrear in pending_credit_line_arrear:
        process_disbursements_in_arrears.delay({
            "line_id": credit_line_arrear.get("credit_line_id", None),
            "process_id": credit_line_arrear.get("id", None)
        })


@shared_task
@handle_exceptions_credit_arrears
def process_disbursements_in_arrears(data_to_process):
    line_data = {}
    days_late_line = 0
    data_to_send = []
    line_id = data_to_process.get("line_id", None)
    process_id = data_to_process.get("process_id", None)
    query = {
        "id": process_id
    }

    if redis.get(process_id):
        return

    redis.set(
        process_id,
        CreditLinesArrearTypes.PENDING.value,
        ex=300
    )

    credit_line_object = CreditLinesQuerySet.get_by_line({'id': line_id})
    credit_line = format_mongo_object(credit_line_object)
    credit_request_id = credit_line.get('credit_request_id', None)
    credit_request = format_mongo_object(CreditRequestQuerySet.find({
        'code': credit_request_id}))

    if not credit_request:
        data_update = {
            "status": CreditLinesArrearTypes.PROCESSED.value,
            "error": f"Credit request {credit_request_id} not found"
        }
        CreditLinesArrearQuerySet.update(query, data_update)
        return
    contact, product_object, _ = get_base_records({
        'contactId': credit_line.get('contact_id'),
        'productId': credit_line.get('product_id')
    })
    product = format_mongo_object(product_object)
    days_late_line = None

    delinquent_disbursements = DisbursementQuerySet.find_all({
        'days_late__gt': 0,
        'credit_line_id': line_id,
        'flow_state': DisbursementStatus.DISBURSED.value
    })

    if not delinquent_disbursements:
        data_update = {
            "status": CreditLinesArrearTypes.PROCESSED.value,
            "error": "Credit line hasn't disbursements in 'request-disbursed' status"
        }
        CreditLinesArrearQuerySet.update(query, data_update)
        return

    line_data['uid'] = credit_line.get('uid')
    total_disbursements = []
    disbursement_data = {}
    mora_amount_accumulated = 0
    total_accumulated = 0
    value_accumulated = 0
    total_amount_of_arrears = 0

    days_late_line = 0
    for app in delinquent_disbursements:
        disbursement = DisbursementHandler.add_additional_information(
            info_disbursements={
                "disbursements": [app], "pagination": {}},
            product=product_object,
            with_calculations=True,
            contact=contact,
            credit_line=credit_line_object,
            raise_error=False
        )

        app = format_mongo_object(app)
        mora_amount = disbursement.get("resume", {}).get("last_quota", {})
        total = disbursement.get("resume", {}).get("total", {})
        value = disbursement.get("resume", {}).get("value", {})
        days_late = app.get("days_late", 0)
        days_late_line = days_late if days_late > days_late_line else days_late_line
        inf_periods = {
            "periodicy": product.get("period", {}).get("type", "")
        }
        expiration_date = "N/A"
        quotas_in_arrears = 0
        all_quotas = app.get("quotas", [])
        if all_quotas:
            expiration_date = all_quotas[-1].get("payment_date", "N/A")
            quotas_in_arrears = len([
                quota for quota in all_quotas if quota.get('is_late') == 1])

        disbursement_data = {
            "uid": app.get("uid", ""),
            "uuid": app.get("uuid", ""),
            "quotas_in_arrears": quotas_in_arrears,
            "quotas": all_quotas,
            "start_date": app.get("plan_start_date", "").split(" ")[0],
            "created_at": app.get("created_at", "").split(" ")[0],
            "principal": app.get("principal", ""),
            "status": app.get("flow_state", ""),
            "days_late": app.get("days_late", ""),
            "expiration_date": expiration_date,
            "payment_date": disbursement.get(
                "disbursements", {})[0].get(
                    "todayToPay", {}).get("date", "N/A"),
            "moratorium_amount": mora_amount,
            "periods": inf_periods,
            "todayToPay": disbursement.get(
                "disbursements", {})[0].get("todayToPay", {})
        }

        total_disbursements.append(disbursement_data)
        total_amount_of_arrears += quotas_in_arrears
        mora_amount_accumulated += mora_amount
        total_accumulated += total
        value_accumulated += value

    total_disbursement = DisbursementHandler.sum_value_disbursements(
        key="principal",
        query={
            "credit_line_id": line_id,
            "flow_state__in": [
                DisbursementStatus.PAID.value,
                DisbursementStatus.DISBURSED.value
            ]
        }
    )

    line_data['total'] = total_accumulated
    line_data['value'] = value_accumulated
    line_data['moratorium_amount'] = mora_amount_accumulated
    line_data['quotas_in_arrears'] = total_amount_of_arrears
    line_data['days_late'] = days_late_line
    line_data['product_uuid'] = product.get("uuid", "")
    line_data['product_name'] = product.get("name", "")
    line_data['disbursements'] = total_disbursements
    line_data['periods'] = inf_periods
    line_data['payment_date'] = disbursement.get(
        "disbursements", {})[0].get(
            "todayToPay", {}).get("date", None)
    line_data['created_at'] = str(credit_line.get("created_at", ""))
    line_data['amount_disbursed'] = credit_line.get("balance")
    line_data['total_disbursement'] = total_disbursement
    data_credit_request = {
        "code": credit_request.get("code", ""),
        "approve_amount": credit_request.get("approve_amount", {}),
        "guarantor": credit_request.get("guarantor", {}),
        "contact": credit_request.get("contact", ""),
    }
    line_data['credit_request'] = data_credit_request
    data_to_send.append(line_data)
    line_data = {}

    if not data_to_send:
        return {}

    source = environ.get('SOURCE_NOTIFICATION_LATE_DISBURSEMENTS', None)
    data_to_publish = {"credit_lines": data_to_send}

    EventBridgeServiceProvider.put_events(
        source=source,
        detail_type='communications',
        detail=json.dumps(data_to_publish)
    )
    data_update = {
        "status": CreditLinesArrearTypes.PROCESSED.value,
        "published": True,
        "data_to_publish": data_to_publish
    }
    CreditLinesArrearQuerySet.update(query, data_update)


@shared_task
def delete_disbursements_and_prepaids_simulated():
    id_disbursements = DisbursementQuerySet.delete_all(
        {'concept': 'simulate_disbursement'},
        {'id'})

    for id in id_disbursements:
        PrepaidQuerySet.delete_find({'disbursement_id': id['id']})


@shared_task
def storage_of_lines_with_many_disbursements():
    logger.info("Corriendo tarea almacenamiento de deuda MNFD: {}".format(
        settings.MAXIMUM_NUMBER_OF_DISBURSEMENTS
    ))
    lines_with_many_disbursements = DisbursementsModel._get_collection().aggregate(
        [
            {'$match': {
                'flow_state': DisbursementStatus.DISBURSED.value}},
            {'$group': {
                '_id': '$credit_line_id',
                'amount_of_disbursements': {'$sum': 1}}},
            {'$match': {
                'amount_of_disbursements': {
                    '$gte': settings.MAXIMUM_NUMBER_OF_DISBURSEMENTS}}}
        ])

    for line in lines_with_many_disbursements:
        credit_line = CreditLinesQuerySet.find({'id': line['_id']})
        DisbursementHandler.get_disbursement({
            'contactId': credit_line['contact_id'],
            'productId': credit_line['product_id'],
            'params': {
                'states': json.dumps(settings.STATES_TO_VALIDATE_IN_REDIS_FOR_PAYMENTS),
                'validateRedis': False
            }})
        PurchaseProcess.get_info(credit_line['uid'])


@shared_task
def debt_storage_call(credit_line_uid: str):
    PurchaseProcess.get_info(credit_line_uid)
    logger.info('Debt storage called successfully')


@shared_task
def generate_payment_report():
    workbook = openpyxl.Workbook()
    disbursment_sheet = workbook.active
    disbursment_sheet.title = "Desembolsos"
    disbursement_value = 'Valor del desembolso'
    credit_line_name = 'Linea de Credito'
    id_client = 'ID de cliente'
    disbursement_id = 'ID de desembolso'
    disbursement_date = 'Fecha de desembolso'
    quotas_numbers = 'Plazo (# cuota 1-6)'
    scheduled_date = 'Fecha programada para el pago de la cuota'
    payment_date_applied = 'Fecha en la que se aplico el pago'
    capital_to_cover_x_quota = 'Capital a cubrir x cuota'
    interes_to_cover_x_quota = 'Interes a cubrir x cuota'
    iva_to_cover_x_quota = 'IVA del interes a pagar x cuota'
    payment_term = 'Pago plazo (valor total a pagar x cuota)'
    # payment keys
    payment_id = 'ID de pago'
    value_paid = 'Valor pagado'
    capital_key = 'Capital'
    interes_key = 'Interes'
    ins_in_arrears = 'Cuotas en mora'
    iva_key = "Iva"
    days_in_arrears = 'Dias en mora'
    headers_disbursement = [
        credit_line_name,
        id_client,
        disbursement_date,
        disbursement_id,
        disbursement_value,
        quotas_numbers,
        scheduled_date,
        capital_to_cover_x_quota,
        interes_to_cover_x_quota,
        iva_to_cover_x_quota,
        payment_term
    ]
    for col_num, header in enumerate(headers_disbursement, 1):
        disbursment_sheet.cell(row=1, column=col_num).value = header

    payment_sheet = workbook.create_sheet("Pagos")
    headers_payments = [
        credit_line_name,
        id_client,
        disbursement_date,
        disbursement_id,
        disbursement_value,
        payment_date_applied,
        payment_id,
        value_paid,
        capital_key,
        interes_key,
        iva_key,
        ins_in_arrears,
        days_in_arrears,
    ]
    for col_num, header in enumerate(headers_payments, 1):
        payment_sheet.cell(row=1, column=col_num).value = header

    logger.info("Running task generate_payment_report")

    row_disbursements = 2
    row_payments = 2
    interes = {}
    interes_amount = 0
    iva_amount = 0
    disbursments_saved = []

    query = {
        "flow_state__in": ["request-disbursed",
                           "request-paid"],
        "credit_line_id__nin": ["62474070ab7831daf52fec7f",
                                "62473e5466aa7e65752fec84"
                                ]
    }
    disbursments = DisbursementQuerySet.find_all(query)
    for disbursment in disbursments:

        credit_line = CreditLinesQuerySet.find(
            {"id": disbursment.credit_line_id}
        )
        if not credit_line:
            continue

        general_information = {
            credit_line_name: credit_line.uid,
            id_client: credit_line.credit_request_id,
            disbursement_date: str(disbursment.plan_start_date),
            disbursement_id: disbursment.uid,
            disbursement_value: disbursment.original_principal,
            #
            payment_date_applied: "",
            payment_id: "",
            value_paid: "",
            capital_key: "",
            interes_key: "",
            iva_key: "",
            ins_in_arrears: "",
            days_in_arrears: disbursment.days_late if disbursment.days_late else 0
        }
        quotas_info = []
        count_late = 0
        for quota in disbursment.quotas:
            if quota['is_late'] == 1:
                count_late += 1

            charges = quota["charges"]
            quotas_info.append({
                quotas_numbers: quota["quota_number"],
                scheduled_date: quota[
                    "payment_date"].replace("-", "/"),
                capital_to_cover_x_quota: charges["capital"],
                interes_to_cover_x_quota: charges["interes"],
                iva_to_cover_x_quota: charges.get("iva", 0),
                payment_term: charges["cuota"],
            })
        general_information[ins_in_arrears] = count_late

        # Disbursment sheet
        if disbursment.uid not in disbursments_saved:
            for key, value in general_information.items():
                if key in headers_disbursement:
                    column_index = headers_disbursement.index(key) + 1
                    disbursment_sheet.cell(
                        row=row_disbursements, column=column_index).value = value

            for quota in quotas_info:
                for key, value in quota.items():
                    column_index = headers_disbursement.index(key) + 1
                    disbursment_sheet.cell(
                        row=row_disbursements, column=column_index).value = value
                row_disbursements += 1
            disbursments_saved.append(disbursment.uid)

        payments = PaymentsQuerySet.find_all({
            "disbursement_id": str(disbursment.id)
        })
        for pay in payments:
            credit_line = CreditLinesQuerySet.find(
                {"id": disbursment.credit_line_id})
            if not credit_line:
                continue

            meta_charges = PaymentsQuerySet.get_meta(pay['meta_charges'])
            meta_charges = bytes_to_json(meta_charges)
            if meta_charges:
                for charge in meta_charges:
                    if charge.get("name", None) == interes_key:
                        interes = charge

            interes_amount = interes.get("neto", 0)
            iva_amount = interes.get("total_taxes", 0)
            original_amount = float(pay["original_amount"])
            capital = float(pay["capital"])
            general_information[payment_date_applied] = pay["date_at"]
            general_information[payment_id] = pay["id"]
            general_information[capital_key] = f"{capital:.2f}"
            general_information[interes_key] = interes_amount
            general_information[iva_key] = iva_amount
            general_information[value_paid] = f"{original_amount:.2f}"
            # Payment sheet
            for key, value in general_information.items():
                if key in headers_payments:
                    column_index = headers_payments.index(key) + 1
                    payment_sheet.cell(
                        row=row_payments, column=column_index).value = value
            row_payments += 1

    name_file = "report.xlsx"
    file_path = "{}{}{}".format(
        settings.STORAGE_FOLDER,
        "/",
        name_file,
    )
    workbook.save(file_path)
    file = (f"report/{name_file}")
    bucket = AWS['payment_bucket']
    logger.info(f"Local file {file_path}")
    S3ServiceProvider.put_file(file_path, file, bucket)
    link = S3ServiceProvider.get_link(file, bucket, 500000)
    logger.info(f"AWS file {link}")


@shared_task
def send_notify_users():

    if not environ.get("SEND_NOTIFICATIONS_PANEL", None):
        return

    if not environ.get("SOURCE_EVENT_BRIDGE_FIREBASE", None):
        logger.error("source SOURCE_EVENT_BRIDGE_FIREBASE is required")
        return

    current_date_str = datetime.now().strftime("%Y-%m-%d")
    # Pipeline for before debt Debt and cut day
    cons_days_late = "disbursement.days_late"
    cons_quotas = "disbursement.quotas"
    cons_disbursements = "data.disbursements"
    cons_elem_match = "$elemMatch"
    cons_get = "$gte"

    query = {
        "created": {
            cons_get: datetime.now().replace(
                hour=0, minute=0,
                second=0, microsecond=0
            )},
        cons_disbursements: {
            cons_elem_match: {
                cons_quotas: {
                    cons_elem_match: {
                        "cut_day": current_date_str
                    }
                },
                cons_days_late: 0
            }
        }
    }
    disbursements = TmpDataQuerySet.find_nested(query)
    ProfileNotify().run(
        disbursements,
        NotifyTemplatesName.CUT_DAY_WHITOUT_DEBT.value
    )

    # Pipeline for one day debt without quotas dates
    data_delete = query[cons_disbursements][
        cons_elem_match].pop(cons_quotas)
    query[cons_disbursements][
        cons_elem_match][cons_days_late] = 1
    disbursements = TmpDataQuerySet.find_nested(query)
    ProfileNotify().run(
        disbursements,
        NotifyTemplatesName.CUT_DAY_DEBT.value
    )
    # Pipeline for >1 day Debt and cut day
    query[cons_disbursements][
        cons_elem_match][cons_quotas] = data_delete

    query[cons_disbursements][
        cons_elem_match][cons_days_late] = {
        cons_get: 2}

    disbursements = TmpDataQuerySet.find_nested(query)
    ProfileNotify().run(
        disbursements,
        NotifyTemplatesName.CUT_DAY_DEBT.value
    )


@shared_task
def notify_app_about_to_arrear():
    product_to_notify = ProductsQuerySet. \
        find_all_query({"collection_report__exists": True})

    if not product_to_notify:
        return {}

    class_notify = NotifyApplicationsCloseToLateOrAfter()
    for product in product_to_notify:
        dates = class_notify.get_dates_from_days(
            {"daysCloseToLate": [],
             "daysOverdue": product.collection_report})
        _, apps = class_notify.get_apps(dates, product.uuid)

        for app in apps:
            save_client_close_to_arrear.delay(app, dates)


@shared_task
def save_client_close_to_arrear(app: dict, dates: dict):
    disbursement = app.get('application')
    quota = app.get('quota')
    contact, product, _ = get_base_records(
        {'contactId': disbursement['contact_id'], 'productId': disbursement['product_id']})
    credit_line = CreditLinesQuerySet.find({'id': disbursement.get('credit_line_id')})
    credit_request = CreditRequestQuerySet.find({'code': credit_line.credit_request_id})
    info_contact = credit_request.contact
    quotas = disbursement.get("quotas", [])
    quotas_late, _ = get_quotas_late(quotas)
    days_left_to_expire = dates.get('datesWithConfig', 0).get(
        quota.get('payment_date'), 0).get('days', 0)
    calculations_config = ProductsQuerySet.get_calculation_config(product)

    calculate_instance = CalculateProcess(
        contact=contact,
        product=product,
        calculations_config=calculations_config,
        disbursement=disbursement,
        specific_date=get_now(True)
    )
    _ = calculate_instance.process()

    values_to_paid = (
        calculate_instance.to_pay_at_date()
        if calculate_instance else ''
    )

    data_to_save = {
        "created_at": get_now(),
        "list_date": get_now(),
        "document": info_contact.get('document_customer', ''),
        "full_name": info_contact.get('full_name', ''),
        "phone": info_contact.get('phone', ''),
        "email": info_contact.get('email', ''),
        "date_disbursed": disbursement.get('plan_start_date'),
        "disbursement_amount": disbursement.get('principal'),
        "credit_line": credit_line.uid,
        "days_left_to_expire": days_left_to_expire,
        "due_date_quota": quota.get('payment_date'),
        "value_due_quota": quota.get('charges', 0).get('cuota', 0),
        "number_quota_late": quotas_late,
        "total_quotas": disbursement.get('periods'),
        "debt_to_date": values_to_paid.get('value')
    }

    ClientCloseToArrearQuerySet.save_record(data_to_save)


class ProfileNotify:
    def __init__(self) -> None:
        self.dynamic_days = "dynamic_days"

    def run(self, records: list, template_name: str):
        template = TemplateQuerySet.find({"name": template_name})
        if not template:
            logger.error(f"Template name {template_name} not found")
            return

        template = template["data"]
        for record in records:
            credit_line_info = record.get("credit_line", "-")
            key_redis = f"notifiaction_panel_{credit_line_info}"

            if redis.get(key_redis):
                continue

            redis.set(
                key_redis,
                key_redis,
                ex=300
            )
            days_late = self.find_days_late(record)
            # add Dynamic days
            items = ["title", "resumen", "detail"]
            for item in items:
                if self.dynamic_days in template["notification"].get(item):
                    template["notification"][item] = template[
                        "notification"][item].replace(
                            self.dynamic_days, days_late)

            info_to_send = self.buld_data_panel_notify(
                template, record)
            self.send_notify(info_to_send)

    def buld_data_panel_notify(self, data_to_notify: dict, detail: dict) -> dict:
        credit_line = detail.get("credit_line", None)
        credit = CreditLinesQuerySet.find({"uid": credit_line})
        if not credit:
            return {}
        contact = ContactQuerySet.find({"id": credit.contact_id})
        if not contact:
            return {}

        data_to_notify["document_id"] = contact["document"]
        data_to_notify["notification"]["date"] = datetime.now(
        ).strftime("%d/%m/%YT%H:%M:%S")
        return data_to_notify

    def send_notify(self, data: dict):
        source = environ.get('SOURCE_EVENT_BRIDGE_FIREBASE', None)
        EventBridgeServiceProvider.put_events(
            source=source,
            detail_type='Notification',
            detail=json.dumps(data)
        )
        logger.info(f"Panel notify sent: {data}")

    def find_days_late(self, data: dict) -> str:
        """
        This funcionality is just for ordinary products

        Args:
            data (dict): _description_

        Returns:
            str: _description_
        """
        days = ""
        disbursements = data.get("disbursements", {})
        if disbursements:
            days = disbursements[0].get("disbursement", {}).get("days_late", 0)
        return str(days)
