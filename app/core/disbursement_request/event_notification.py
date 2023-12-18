import json
from os import environ
from config import logger
from celery import shared_task
from app.core.common.helpers import get_base_records
from app.core.common.exceptions import TemplateNotFound
from app.core.common.utils import format_mongo_object, get_now
from app.core.common.calculate_process import CalculateProcess
from app.core.disbursement_request.map_dict import update_data_map
from app.core.disbursement_request.handlers_errors import handle_exceptions_notify_app
from app.core.common.infraestructure.queryset import (
    ProductsQuerySet,
    CreditLinesQuerySet,
    DisbursementQuerySet,
    CreditRequestModel,
    TemplateQuerySet
)
from app.core.common.infraestructure.event_bridge_service_provider import (
    EventBridgeServiceProvider
)


@shared_task()
@handle_exceptions_notify_app
def notify_about_to_be_late_or_after(
        app: dict, _: dict, date_configuration: dict):
    logger.info("notify_about_to_be_late_or_after check")
    contact, product, _ = get_base_records(
        {'contactId': app['contact_id'], 'productId': app['product_id']})
    credit_line = CreditLinesQuerySet.find({'id': app['credit_line_id']})
    disbursement = DisbursementQuerySet.find({'uid': app.get('uid')})
    credit_request = CreditRequestModel.find(
        {'code': credit_line.credit_request_id})

    date = (date_configuration['date']
            if 'date' in date_configuration else get_now())
    calculations_config = ProductsQuerySet.get_calculation_config(product)
    calculate_instance = CalculateProcess(
        contact=contact,
        product=product,
        calculations_config=calculations_config,
        disbursement=disbursement,
        specific_date=date
    )
    _ = calculate_instance.process()
    last_quota_late = 0
    info_disbursement = format_mongo_object(disbursement)
    quotas = info_disbursement.get("quotas", [])
    for quotas_late in quotas:
        if quotas_late.get("is_late", None) == 1:
            last_quota_late = quotas_late.get("quota_number", None)
        else:
            break
    info_disbursement["quotas_late"] = quotas[-1].get(
        "quota_number") if quotas else "-"
    info_disbursement["last_quota_late"] = last_quota_late

    values_to_paid = (
        calculate_instance.to_pay_at_date()
        if calculate_instance else ''
    )
    template = "recordatorio-dia-de-pago"
    if date_configuration.get("type", None) == "close":
        template = "recordatorio-mora-dia-de-pago"

    name_template = '{}-{}'.format(
        template,
        date_configuration.get('days')
    )
    context = {
        "credit_request": format_mongo_object(credit_request),
        "values_to_paid": values_to_paid,
        "credit_line": format_mongo_object(credit_line),
        "disbursement": info_disbursement
    }
    data_to_map = TemplateQuerySet.find({"name": name_template})

    if not data_to_map:
        logger.error(f"Template name {name_template} not found")
        raise TemplateNotFound(name_template)

    response = update_data_map(
        data_to_map["data"],
        data_to_map["data"]["vars_to_map"],
        context)
    response.pop("vars_to_map")

    source = environ.get(
        'SOURCE_SEND_EMAIL',
        'comunications.aliatu.email.templates'
    )
    data_to_send = json.dumps(response)
    EventBridgeServiceProvider.put_events(
        source=source,
        detail_type='Notification',
        detail=data_to_send
    )
    data_to_log = "send email Data: {}".format(
        data_to_send
    )
    logger.info(data_to_log)
