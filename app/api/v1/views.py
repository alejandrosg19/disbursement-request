import os
import json
import falcon
import logging
import traceback
from config import api
from config import logger
from spectree import Response
from app.core.common.utils import get_now
from app.core.tasks.handlers import TasksHandler
from app.core.product.handlers import ProductHandler
from app.core.products.otp.process import OtpProcess
from app.core.payments.handlers import PaymentsHandler
from app.core.commands.handlers import CommandsHandler
from app.core.credit_line.tasks import create_credit_line
from app.core.credit_line.handlers import CreditLineHandler
from app.core.products.purchase.process import PurchaseProcess
from app.core.credit_request.handlers import CreditRequestHandler
from app.core.disbursement_request.handlers import DisbursementHandler
from app.core.template.handlers import TemplateHandler
from sentry_sdk import (
    capture_message,
    configure_scope
)
from app.api.v1.serializers.contact import (
    DeleteInfoContactResponseSerializer,
    GeneralContactBank,
    FindOrCreateContactResponseSerializer,
    FindOrCreateContactSerializer,
)
from app.api.v1.serializers.product import (
    GetProducTransitionsResponseSerializer
)
from app.api.v1.serializers.disbursements import (
    ApplicationTransitionResponseSerializer,
    ApplicationTransitionSerializer,
    CalculatorDisbursementResponseSerializer,
    CompaniesDisbursementsByStateResponseSerializer,
    CompaniesDisbursementsResponseSerializer,
    CreateDisbursementResponseSerializer,
    CreateDisbursementSerializer,
    DisbursementAmountToPayResponseSerializer,
    DisbursementAmountToPaySerializer,
    DisbursementBankInfoResponseSerializer,
    DisbursementIsActiveResponseSerializer,
    DisbursementIsOpenResponseSerializer,
    DisbursementPaymentResponseSerializer,
    DisbursementPrepaidResponseSerializer,
    GeneralInfoDisbursementResponseSerializer,
    GetAllDisbursementResponseSerializer,
    GetDisbursementFiltersResponseSerializer,
    ItemReturnResponseSerializer,
    ItemReturnSerializer,
    ItemsGetAllDisbursementFilters,
    ItemsGetDisbursementCompanyFilters,
    ItemsGetDisbursementFilters,
    ItemsGetTransactionFilters,
    PrepaidSerializer,
    TransactionsResponseSerializer,
    UpdateContactDisbursementSerializer,
    GetAllInfoContact,

)
from app.api.v1.serializers.credit_line import (
    BadRequestSerializer,
    CreateCreditLineBusSerializer,
    CreateCreditLineResponseErrorSerializer,
    CreateCreditLineResponseSerializer,
    CreateCreditLineSerializer,
    CreditInfoResponseSerializer,
    CreditLinesInfoResponseSerializer,
    CreditLinesReqResponseSerializer,
    CreditLinesRequestGeneralResponseSerializer,
    CreditLinesRequestSerializer,
    CreditLinesRequestUpdateApplySerializer,
    CreditLinesRequestUpdateSerializer,
    GeneralCreditLineResponseSerializer,
    GetCreditLineResponseSerializer,
    ItemsGetCreditLinesRequestFilters,
    ItemsGetLineFilters,
    UpdateCreditLineSerializer)
from app.api.v1.serializers.payments import (
    CreatePaymentSerializer,
    InfoSavesuccessfullySave,
    OtpResponseSerializer, OtpSerializer,
    PaymentPlanResponseSerializer,
    PaymentPlanSerializer,
    PaymentMethodsResponseSerializer,
    PaymentReverseSerializer,
    PurchaseResponseSerializer,
    PurchaseSerializer,
    ReAmortizationPaymentsSerializer,
    ReverseResponseSerializer,
    ReverseSerializer,
    ListPayments)
from app.api.v1.serializers.credit_request import (
    GetCreditRequestResponde,
    GetRequestUpdateResponde,
    CreateUpdateRequestResponse,
    ItemsGetCreditRequestFilters,
    ItemsGetUpdateRequestsFilters,
    CreateUpdateRequestSerializer,
    AcceptDennyUpdateRequestResponse,
    AcceptDennyUpdateRequestSerializer,
)
from app.api.v1.serializers.template import EmailTemplateSerializer


def _handle_exception(error, back_trace):
    server_error = None
    message = {
        'date': get_now()
    }
    if hasattr(error, 'code'):
        incoming_message = error.message if "message" in dir(
            error) else str(error)
        message["status_code"] = error.code
        message["message"] = incoming_message
        server_error: False
    else:
        message["status_code"] = 500
        message["message"] = "error sent to error logs"
        logger.warning(str(
            back_trace).replace("python3.6", "").replace(
                "python3.9", "").replace(
                    "version", "").replace(
                        "python", ""))
        server_error: True
        with configure_scope() as scope:
            scope.set_extra('errors', str(error))
            scope.set_extra('back_trace', str(back_trace))
            capture_message(error)
            logging.error(str(error))
    message['error'] = str(error)
    return (message, server_error)


class ProductView:
    @api.validate(
        resp=Response(
            HTTP_200=GetProducTransitionsResponseSerializer,
            HTTP_403=None
        ), tags=['Product']
    )
    def on_get_product_transitions(self, request, response, uuid_product):
        """
        Get all transitions and actions from product
        """
        try:
            result = ProductHandler.get_product_transitions(uuid_product)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class DisbursementView:
    @api.validate(
        json=CreateDisbursementSerializer,
        resp=Response(
            HTTP_200=CreateDisbursementResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post(self, request, response, contact_id, product_id):
        """
        Create disbursement
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = DisbursementHandler.create_disbursement(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=DisbursementIsActiveResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post_is_active(self, request, response, contact_id, product_id):
        """
        Get disbursements actives
        """
        params = {
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = DisbursementHandler.is_active(params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=DisbursementIsOpenResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post_is_open(self, request, response, contact_id, product_id):
        """
        Get disbursements opens
        """
        params = {
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = DisbursementHandler.is_open(params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post_update_constans(self, request, response, app_type,
                                uid):
        """
        Update disbursement/credit_line constants
        """
        data = request.media or {}
        params = {
            'app_type': app_type,
            'uid': uid
        }
        try:
            result = DisbursementHandler \
                .update_calculator_configuration(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=UpdateContactDisbursementSerializer,
        resp=Response(
            HTTP_200=InfoSavesuccessfullySave,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post_forms(self, request, response, contact_id, disbursement_id):
        """
        Upload or update the form in the contact_form field of the disbursement
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id
        }
        try:
            result = DisbursementHandler.forms(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        tags=['Disbursement']
    )
    def on_post_proof(self, request, response, contact_id, disbursement_id):
        """
        Store proof of payment
        """
        data = request.get_param('proof')
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id
        }
        try:
            result = DisbursementHandler.proof(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=GetDisbursementFiltersResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement'],
        query=ItemsGetDisbursementFilters
    )
    def on_get(self, request, response, contact_id, product_id):
        """
        Get disbursement
        """
        params = {
            'params': request.params,
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = DisbursementHandler.get_disbursement(params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_get_disbursement_detail(self, _, response, app, date):
        """
        Get disbursement
        """
        try:
            result = DisbursementHandler.disbursement_detail(app, date)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=CalculatorDisbursementResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_get_calculator(self, request, response, contact_id,
                          disbursement_id):
        """
        Get calculator settings for a disbursement
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id
        }
        try:
            result = DisbursementHandler \
                .get_calculator_configuration(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_repair(self, request, response):
        """
        Repair disbursement
        """
        data = request.media
        try:
            result = DisbursementHandler.repair(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=GetAllDisbursementResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement'],
        query=ItemsGetAllDisbursementFilters
    )
    def on_get_all(self, request, response):
        """
        Get all disbursement
        """
        data = request.params
        try:
            result = DisbursementHandler.all_disbursements(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_get_calculator_detail(self, _, response, disbursment_uid, date):
        """
        Create disbursement
        """
        params = {
            'disbursement': disbursment_uid,
            'date': date
        }
        try:
            code, data = DisbursementHandler.disbursement_calculator_object(
                params)
            response.status = code
            response.media = data
        except Exception as e:
            format_error(e, response)


class ApplicationPaymentPlanView:
    @api.validate(
        json=PaymentPlanSerializer,
        resp=Response(
            HTTP_200=PaymentPlanResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post(self, request, response, contact_id, product_id):
        """
        Payment plan simulator
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = DisbursementHandler.payment_plan(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_payment_plan_by_credit_line(self, request, response, credit_line_uid):
        """
        Payment plan simulator
        """
        data = request.media
        try:
            result = DisbursementHandler.payment_plan_by_credit_line(
                data, credit_line_uid)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_payment_plan_by_credit_request(self, request, response, code):
        """
        Payment plan simulator by credit request
        """
        data = request.media
        try:
            result = DisbursementHandler.payment_plan_by_credit_request(
                data, code)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class ApplicationTransitionView:
    @api.validate(
        json=ApplicationTransitionSerializer,
        resp=Response(
            HTTP_200=ApplicationTransitionResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post(self, request, response, contact_id, disbursement_id, state):
        """
        Change disbursement status
        """
        data = request.media if request.media else {}
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id,
            'state': state,
        }
        try:
            disbursement_updated = DisbursementHandler.change_state(
                params,
                data
            )
            response.status = falcon.HTTP_200
            response.media = {
                "id": str(disbursement_updated.id),
                "uid": disbursement_updated.uid
            }
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=ApplicationTransitionSerializer,
        resp=Response(
            HTTP_200=GeneralInfoDisbursementResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post_change_state_line(self, request, response, credit_line, new_state):
        """
        Change disbursement status for line
        """
        data = request.media if request.media else {}
        params = {
            'creditLineId': credit_line,
            'state': new_state,
        }
        try:
            disbursement_updated = DisbursementHandler.change_state_for_line(
                params,
                data
            )
            response.status = falcon.HTTP_200
            response.media = disbursement_updated
        except Exception as e:
            format_error(e, response)


class CreditLineView:
    @api.validate(
        resp=Response(
            HTTP_200=GeneralCreditLineResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line']
    )
    def on_get_validate_line(self, request, response, credit_line):
        """
        Validate credit line
        """
        try:
            result = CreditLineHandler.validate_line(credit_line)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreateCreditLineSerializer,
        resp=Response(
            HTTP_200=CreateCreditLineResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line']
    )
    def on_post_create(self, request, response, contact_id, product_id):
        """
        Create credit line
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = CreditLineHandler.create(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreateCreditLineBusSerializer,
        resp=Response(
            HTTP_200=CreateCreditLineResponseSerializer,
            HTTP_403=None,
            HTTP_500=CreateCreditLineResponseErrorSerializer
        ), tags=['Credit Line']
    )
    def on_post_create_credit_line(self, request, response):
        """
        Create credit line BUS
        """
        data = request.media

        try:
            res = create_credit_line(
                body_message={"Message": json.dumps(data["Message"])},
                receipt_handle=None,
                incoming_payment_queue=None,
            )
            response.status = falcon.HTTP_200
            response.media = res
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=GetCreditLineResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line'],
        query=ItemsGetLineFilters
    )
    def on_get_line_by_contact(self, request, response, contact_id):
        """
        Get credit line
        """
        params = {
            'params': request.params,
            'contactId': contact_id,
        }
        try:
            result = CreditLineHandler.get_line(params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=UpdateCreditLineSerializer,
        resp=Response(
            HTTP_200=CreateCreditLineResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line']
    )
    def on_put_by_client_product(self, request, response, contact_id,
                                 product_id):
        """
        Update credit line from by contact and product
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'productId': product_id
        }
        try:
            result = CreditLineHandler.update_credit_line(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=UpdateCreditLineSerializer,
        resp=Response(
            HTTP_200=CreateCreditLineResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line']
    )
    def on_put_line(self, request, response, credit_line):
        """
        Update credit line from by line
        """
        data = request.media
        params = {
            'creditLine': credit_line
        }
        try:
            result = CreditLineHandler.update_line(params, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=CreateCreditLineResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line']
    )
    def on_delete(self, request, response, credit_line, contact_id):
        """
        Delete credit line
        """
        params = {
            'creditLine': credit_line,
            'contactId': contact_id
        }
        try:
            result = CreditLineHandler.delete_credit_line(params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=DeleteInfoContactResponseSerializer,
            HTTP_403=None
        ), tags=['Delete info contact']
    )
    def on_delete_credit_line_payments_and_disbursements(self, request, response, contact_id):
        """
        Delete credit line, payments and disbursement
        """
        params = {
            'contactId': contact_id
        }
        try:
            result = CreditLineHandler.delete_credit_line_payments_and_disbursements(
                params,
                request.media
            )
            response.status = falcon.HTTP_200
            response.media = result

        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=CreditLinesInfoResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line'],
        query=None
    )
    def on_get_credit_lines(self, request, response):
        """
        Get credit lines with late quotas
        """
        try:
            result = CreditLineHandler.credit_lines(request.params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreditLinesRequestSerializer,
        resp=Response(
            HTTP_200=CreditLinesRequestGeneralResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line Update request'],
        query=None
    )
    def on_post_update_request(self, request, response):
        """
        Create request for credit amount update
        """
        try:
            data = request.media
            result = CreditLineHandler.update_request(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreditLinesRequestUpdateSerializer,
        resp=Response(
            HTTP_200=CreditLinesRequestGeneralResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line Update request'],
        query=None
    )
    def on_put_update_request_put(self, request, response, update_request_uid):
        """
        Update credit amount update request
        """
        try:
            data = request.media
            result = CreditLineHandler.put_update_request(
                update_request_uid,
                data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=CreditLinesReqResponseSerializer,
            HTTP_403=None
        ), tags=['Credit Line Update request'],
        query=ItemsGetCreditLinesRequestFilters
    )
    def on_get_update_request(self, request, response):
        """
        Get credit amount update request
        """
        try:
            result = CreditLineHandler.get_update_requests(request.params)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreditLinesRequestUpdateApplySerializer,
        resp=Response(
            HTTP_200=CreditLinesRequestGeneralResponseSerializer, HTTP_403=None
        ),
        tags=["Credit Line Update request"],
        query=None,
    )
    def on_post_update_request_apply(
            self, request, response, update_request_uid):
        """
        Apply credit amount update request
        """
        try:
            result = CreditLineHandler.update_request_apply(
                update_request_uid,
                request.media
            )
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_put_credit_line_on_demand(self, request, response, credit_line_uid):
        """
        Get credit line
        """
        try:
            result = CreditLineHandler.update_credit_line_on_demand(
                credit_line_uid, request.media)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Applications constants']
    )
    def on_get_applications_constants(self, request, response, app_type):
        """
        Create/update template
        """
        try:
            result = CreditLineHandler.applications_constants(
                app_type,
                request.params
            )
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Applications constants']
    )
    def on_get_all_applications_constants(self, request, response, product_uuid):
        """
        Create/update template
        """
        try:
            result = CreditLineHandler.all_applications_constants(
                product_uuid,
                request.params
            )
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class DisbursementPaymentView:
    @api.validate(
        resp=Response(
            HTTP_200=DisbursementPaymentResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_get(self, request, response, contact_id):
        """
        Get payments by client
        """
        params = {
            'params': request.params,
            'contactId': contact_id
        }
        try:
            payments = DisbursementHandler.get_payments_by_client(
                params
            )
            response.status = falcon.HTTP_200
            response.media = {
                "data": payments,
            }
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=TransactionsResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement'],
        query=ItemsGetTransactionFilters
    )
    def on_get_transactions(self, request, response):
        """
        Get transactions
        """
        try:
            payments = DisbursementHandler.get_transactions_by_client(
                params=request.params
            )
            response.status = falcon.HTTP_200
            response.media = {
                "data": payments,
            }
        except Exception as e:
            format_error(e, response)


class DisbursementAmountToPayView:
    @api.validate(
        json=DisbursementAmountToPaySerializer,
        resp=Response(
            HTTP_200=DisbursementAmountToPayResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post(self, request, response, contact_id, disbursement_id):
        """
        Get amount to pay of a disbursement
        """
        data = request.media.get("data", {})
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id,
            "request": request
        }
        try:
            payments = DisbursementHandler.get_amount_to_pay(
                params,
                data
            )
            response.status = falcon.HTTP_200
            response.media = {
                "data": payments,
            }
        except Exception as e:
            format_error(e, response)


class DisbursementBankInfoView:
    @api.validate(
        json=GeneralContactBank,
        resp=Response(
            HTTP_200=DisbursementBankInfoResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post(self, request, response, contact_id, disbursement_id):
        """
        Update disbursement bank information
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id,
        }
        try:
            payments = DisbursementHandler.update_bank_info(
                params,
                data
            )
            response.status = falcon.HTTP_200
            response.media = {
                "data": payments,
            }
        except Exception as e:
            format_error(e, response)


class DisbursementPrepaidView:
    @api.validate(
        json=PrepaidSerializer,
        resp=Response(
            HTTP_200=DisbursementPrepaidResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_post(self, request, response, contact_id, disbursement_id):
        """
        Create or update prepaid
        """
        data = request.media
        params = {
            'contactId': contact_id,
            'disbursedId': disbursement_id,
        }
        try:
            payments = DisbursementHandler.create_or_update_prepaid(
                params,
                data
            )
            response.status = falcon.HTTP_200
            response.media = {
                "data": payments,
            }
        except Exception as e:
            format_error(e, response)


class CompaniesDisbuersementsView:
    @api.validate(
        resp=Response(
            HTTP_200=CompaniesDisbursementsResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement'],
        query=ItemsGetDisbursementCompanyFilters
    )
    def on_get(self, request, response, companie_uuid):
        """
        Get disbursements by company
        """
        data = request.params
        params = {
            'companie_uuid': companie_uuid,
            'params': data,
        }
        try:
            disbursements = DisbursementHandler.get_companies_disbursements(
                params
            )
            response.status = falcon.HTTP_200
            response.media = disbursements
        except Exception as e:
            format_error(e, response)


class CompaniesDisbuersementsByStateView:
    @api.validate(
        resp=Response(
            HTTP_200=CompaniesDisbursementsByStateResponseSerializer,
            HTTP_403=None
        ), tags=['Disbursement']
    )
    def on_get(self, request, response, companie_uuid, flow_state):
        """
        Get disbursements by company, state and date
        """
        data = request.params
        params = {
            'companie_uuid': companie_uuid,
            'flow_state': flow_state,
            'params': data,
        }
        try:
            payments = DisbursementHandler.get_companie_disbursements_by_state(
                params
            )
            response.status = falcon.HTTP_200
            response.media = payments
        except Exception as e:
            format_error(e, response)


class FindOrCreateContactView:
    @api.validate(
        json=FindOrCreateContactSerializer,
        resp=Response(
            HTTP_200=FindOrCreateContactResponseSerializer,
            HTTP_403=None
        ), tags=['Contact']
    )
    def on_post(self, request, response):
        """
        Get or create contact
        """
        data = request.media
        try:
            info_contact = DisbursementHandler.find_or_create_contact(
                data
            )
            response.status = falcon.HTTP_200
            response.media = info_contact
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=GetAllInfoContact,
            HTTP_403=None
        ), tags=['Contact']
    )
    def on_get_all_info(self, request, response):
        """
        Get all information contact
        """
        try:
            result = DisbursementHandler.get_all_info(request.params)
            response.status = falcon.HTTP_200
            response.media = result

        except Exception as e:
            format_error(e, response)


class PaymentsView:
    @api.validate(
        resp=Response(
            HTTP_200=PaymentMethodsResponseSerializer,
            HTTP_400=None
        ), tags=['Payments']
    )
    def on_get(self, request, response):
        """
        Get payment methods
        """
        try:
            payment_methods = PaymentsHandler.get_payment_methods()
            response.status = falcon.HTTP_200
            response.media = payment_methods
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_400=None
        ), tags=['Payments']
    )
    def on_put_update_payment(self, request, response, pay_id):
        """
        Update payment
        """
        data = request.media
        data["pay_id"] = pay_id
        try:
            payment_methods = PaymentsHandler.update_payment(data)
            response.status = falcon.HTTP_200
            response.media = payment_methods
        except Exception as e:
            format_error(e, response)

    def on_get_payments_request(self, request, response):
        """
        Get payment requests
        """
        try:
            payment_methods = PaymentsHandler.get_payment_requests(
                request.params)
            response.status = falcon.HTTP_200
            response.media = payment_methods
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=ListPayments,
            HTTP_400=None
        ), tags=['Payments']
    )
    def on_get_by_payment_reference(self, request, response, payment_reference):
        """
        Get payment by payment reference
        """
        params = {
            'paymentReference': payment_reference
        }
        try:
            payment = PaymentsHandler.get_payment_by_reference(params)
            response.status = falcon.HTTP_200
            response.media = payment
        except Exception as e:
            format_error(e, response)

    def on_put_delete_payments_request(self, request, response):
        """
        Put payment request
        """
        try:
            payment_methods = PaymentsHandler.put_delete_payment_requests(
                request.params)
            response.status = falcon.HTTP_200
            response.media = payment_methods
        except Exception as e:
            format_error(e, response)

    def on_put_delete_payments(self, request, response):
        """
        Put payments
        """
        try:
            payment_methods = PaymentsHandler.put_delete_payments(
                request.params)
            response.status = falcon.HTTP_200
            response.media = payment_methods
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=ReAmortizationPaymentsSerializer,
        resp=Response(
            HTTP_400=None
        ), tags=['Payments']
    )
    def on_post_re_amortization_payments(self, request, response):
        """
        Re amortization payments
        """
        data = request.media
        try:
            result = PaymentsHandler.re_amortization_payments(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_execute_query(self, request, response):
        """
        Execute query payments
        """
        data = request.media
        try:
            result = PaymentsHandler.query_payments(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class ExternalIntegrationView:
    @api.validate(
        json=ReverseSerializer,
        resp=Response(
            HTTP_200=ReverseResponseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_reverse(self, request, response):
        """
        Reverse purchase and disbursement created
        """
        data = request.media
        try:
            result = OtpProcess.reverse_of_purchase(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=OtpSerializer,
        resp=Response(
            HTTP_200=OtpResponseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_otp(self, request, response):
        """
        Validate and store otp code
        """
        data = request.media if request.media else {}
        try:
            result = OtpProcess.store_otp(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=PurchaseSerializer,
        resp=Response(
            HTTP_200=PurchaseResponseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_transaction(self, request, response):
        """
        Create disbursement by purchase
        """
        data = request.media if request.media else {}
        try:
            result = OtpProcess.store_transaction(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=ItemReturnSerializer,
        resp=Response(
            HTTP_200=ItemReturnResponseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_return(self, request, response):
        """
        Partial or total return of purchase
        """
        data = request.media if request.media else {}
        try:
            result = OtpProcess.items_return(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=CreditInfoResponseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_get_information(self, request, response, credit_line_uid):
        """
        Get disbursement of the purchase
        """
        try:
            result = PurchaseProcess.get_info(
                credit_line_uid,
                params=request.params
            )
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreatePaymentSerializer,
        resp=Response(
            HTTP_200=CreditInfoResponseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_payment(self, request, response):
        """
        Make payment for purchase
        """
        data = request.media if request.media else {}
        try:
            result = PurchaseProcess.make_payment(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=PaymentReverseSerializer,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_payment_reverse(self, request, response, reference):
        """
        Reverse payment of the purchase
        """
        try:
            result = PurchaseProcess.make_reverse(reference)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=None,
            HTTP_400=BadRequestSerializer,
            HTTP_401=None,
            HTTP_403=None,
            HTTP_404=None,
            HTTP_405=None,
            HTTP_500=None
        ), tags=['Product']
    )
    def on_post_reverse_item_return(self,
                                    request,
                                    response,
                                    reverse_reference,
                                    purchase_id,
                                    ):
        """
        Reverse the partial or total return
        """
        data = {
            "purchase_id": purchase_id,
            "reverse_reference": reverse_reference
        }
        try:
            result = OtpProcess.restore_info_reverse(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class CommandsView:
    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Commands']
    )
    def on_post(self, request, response):
        """
        Migrate products
        """
        try:
            result = CommandsHandler.migrate_products()
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Commands']
    )
    def on_post_migrate_credit_request(self, request, response):
        """
        Migrate credit_request
        """
        data = request.media if request.media else {}
        try:
            result = CommandsHandler.migrate_credit_request(
                code=data.get('code', None))
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class CreditRequestView:

    @api.validate(
        resp=Response(
            HTTP_200=GetCreditRequestResponde,
            HTTP_403=None
        ), tags=['Credit Request'],
        query=ItemsGetCreditRequestFilters
    )
    def on_get(self, request, response):
        """
        Get Credit Request
        """
        try:
            credit_requests = CreditRequestHandler.get_credit_request(
                request.params)
            response.status = falcon.HTTP_200
            response.media = credit_requests
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=CreateUpdateRequestSerializer,
        resp=Response(
            HTTP_200=CreateUpdateRequestResponse,
            HTTP_403=None
        ), tags=['Credit Request']
    )
    def on_post(self, request, response, code):
        """
        Create update request credit_request
        """
        data_update = request.media
        try:
            result = CreditRequestHandler.create_update_request(
                code, data_update)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        resp=Response(
            HTTP_200=GetRequestUpdateResponde,
            HTTP_403=None
        ), tags=['Credit Request'],
        query=ItemsGetUpdateRequestsFilters
    )
    def on_get_update_request(self, request, response):
        """
        Get request update
        """
        try:
            update_requests = CreditRequestHandler.get_update_request(
                request.params)
            response.status = falcon.HTTP_200
            response.media = update_requests
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=AcceptDennyUpdateRequestSerializer,
        resp=Response(
            HTTP_200=AcceptDennyUpdateRequestResponse,
            HTTP_403=None
        ), tags=['Credit Request']
    )
    def on_post_accept_denny_update_request(self, request, response, uid):
        """
        Accept or denny update request
        """
        data = request.media
        try:
            result = CreditRequestHandler.accept_denny_update_request(
                uid, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class TaskView:
    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Tasks']
    )
    def on_post(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.execute_manual_task(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_calculator(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.calculator_api(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_send_reporter(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.send_reporter(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_release_capital(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.release_capital(
                data.get("credit_line_id", None))
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_run_automatic_transitions(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.run_automatic_transition(
                data.get("credit_line", None))
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_get_get_redis(self, response, redis_key):
        """
        Run task
        """
        try:
            result = TasksHandler.get_redis_key(redis_key)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_put_remove_redis_key(self, _, response, credit_line_id):
        """
        Run task
        """
        try:
            result = TasksHandler.delete_redis_key(credit_line_id)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_put_manual_update_disbursement(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.manual_update_disbursement(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_run_action(self, request, response):
        """
        Run task
        """
        data = request.media if request.media else {}
        try:
            result = TasksHandler.run_action(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_get_logs(self, _, response):
        """
        Run task
        """
        try:
            result = TasksHandler.get_logs()
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_delete_logs(self, _, response):
        """
        Run task
        """
        try:
            result = TasksHandler.delete_logs()
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_get_meta(self, request, response):
        """
        Run task
        """
        data = request.params if request.params else {}
        try:
            result = TasksHandler.meta(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    def on_post_purge(self, request, response):
        """
        Run task
        """
        data = request.params if request.params else {}
        try:
            result = TasksHandler.purge(data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class TemplateView:
    @api.validate(
        json=EmailTemplateSerializer,
        resp=Response(
            HTTP_200=EmailTemplateSerializer,
            HTTP_403=None
        ), tags=['Emails']
    )
    def on_post(self, request, response, name_template):
        """
        Create/update template
        """
        data = request.media
        try:
            result = TemplateHandler.create(name_template, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=None,
        resp=Response(
            HTTP_200=EmailTemplateSerializer,
            HTTP_403=None
        ), tags=['Emails']
    )
    def on_get(self, _, response, name_template):
        """
        Create/update template
        """
        try:
            result = TemplateHandler.get(name_template)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)

    @api.validate(
        json=EmailTemplateSerializer,
        resp=Response(
            HTTP_200=EmailTemplateSerializer,
            HTTP_403=None
        ), tags=['Emails']
    )
    def on_put(self, request, response, name_template):
        """
        Create/update template
        """
        data = request.media
        try:
            result = TemplateHandler.update(name_template, data)
            response.status = falcon.HTTP_200
            response.media = result
        except Exception as e:
            format_error(e, response)


class HealthViews:

    @api.validate(
        resp=Response(
            HTTP_200=None,
            HTTP_403=None
        ), tags=['Meta']
    )
    def on_get(self, request, response):
        """
        Service status
        """
        output = {
            "status": "{} v2.41".format(os.getenv('TITLE'))
        }
        params = request.params
        if params:
            key = list(params.keys())[0]
            logger.info({key: os.getenv(key)})

        response.media = output
        response.status = falcon.HTTP_200


def format_error(error, response):
    message, server_error = _handle_exception(
        error, traceback.format_exc())
    response.status = falcon.HTTP_500 if server_error else falcon.HTTP_400
    response.media = message
