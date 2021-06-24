from pydantic import BaseModel
from typing import Optional
from config import settings
import json


class ResponseSerializer:
    def __init__(self):
        with open(settings.SERIALIZER_RESPONSE) as response:
            self.data = json.load(response)

    def get_response_serializer(self, key: str) -> dict:
        return self.data.get(key, None)


ResponseSerializer = ResponseSerializer()


class CreateDisbursementSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class UpdateCalculatorDisbursementSerializer(BaseModel):
    constants: dict = ResponseSerializer \
        .get_response_serializer("GeneralInfoAmount")


class UpdateContactDisbursementSerializer(BaseModel):
    forms: dict = ResponseSerializer \
        .get_response_serializer("PaymentPlanResponse")["0"]["ContactInfo"]


class PaymentPlanSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class CreateCreditLineSerializer(BaseModel):
    amount: int
    max_quotas_allowed: int
    code: Optional[str]


class GetCreditLineSerializer(BaseModel):
    product: Optional[str]
    credit_line: Optional[str]


class UpdateCreditLineSerializer(BaseModel):
    payment_day: Optional[int]
    max_quotas_allowed: Optional[int]
    is_active: Optional[bool]
    amount_allowed: Optional[int]
    base: Optional[int]


class ApplicationTransitionSerializer(BaseModel):
    startDate: Optional[str]


class DisbursementAmountToPaySerializer(BaseModel):
    startDate: str


class DisbursementBankInfoSerializer(BaseModel):
    destination_account_owner_name: str
    destination_bank_key: str
    destination_bank_name: str
    destination_account_type: str
    destination_account_num: str
    origin_bank_name: str
    origin_account_type: str
    origin_account_num: str


class PrepaidSerializer(BaseModel):
    scope: str
    name: str
    value: str
    description: str
    binded_to: str
    code: str
    meta_info: str


class FindOrCreateContactSerializer(BaseModel):
    document: int
    document_type: Optional[str]
    email: Optional[str]
    name: Optional[str]
    custom_identifier: Optional[str]
    nationality: Optional[str]


# RESPONSE --------------------------------------------------------------------

# GENERAL INFO------------------------------------


class InfoPaginationResponseSerializer(BaseModel):
    totalRecords: int
    totalPages: int
    perPage: int
    pageNumber: int


class InfoSavesuccessfullySaveSerializer(BaseModel):
    message: str


class InfoForgiveSerializer(BaseModel):
    forgivenAmount: float


# API RESPONSE--------------------------------------
class ApplicationTransitionResponseSerializer(BaseModel):
    id: str
    uid: str


class ListPaymentesResponseSerializer(BaseModel):
    id: int
    application: str
    pay_at: str
    amount: float
    capital: float
    totalCharges: float
    chargesDetail: float
    balance: int
    paymentGateway: str


class BankInfoResponseSerializer(BaseModel):
    bank_name: str
    account_type: str
    account_num: str


class InfoConstantsResponseSerializer(BaseModel):
    administracion_constant: int
    tecnologia_constant: int
    seguro_constant: int
    interes_constant: int
    iva_constant: float


class GeneralInfoDisbursement(BaseModel):
    id: str
    uid:  str
    contact_id: str
    product_id: str
    flow_state:  str
    value: int
    period_type: str
    periods: int
    principal: float
    plan_finish_date: str
    plan_start_date: str
    is_active: int
    contact_bank: dict = BankInfoResponseSerializer
    contact_form: dict


class GeneralInfoAmount(BaseModel):
    amountAllowed: float
    amountEnabled: float
    base: float
    balance: float


class DisbursementProofResponseSerializer(BaseModel):
    path: str


class SlugCreditLineResponseSerializer(BaseModel):
    amounts: list = ResponseSerializer \
        .get_response_serializer("GeneralInfoAmount")
    credit_line: str
    is_active: bool
    is_blocked: bool
    line_state: str
    max_quotas_allowed: int


class ListMicrocreditoResponseSerializer(BaseModel):
    uid: str
    state: str
    plan_start_date: str


class PaymentsResponseSerializer(BaseModel):
    payments: list = ResponseSerializer \
        .get_response_serializer("ListPaymentesResponseSerializer")


class MicrocreditoResponseSerializer(BaseModel):
    microcredito: list = ResponseSerializer \
        .get_response_serializer("ListMicrocreditoResponseSerializer")


class DisbursementPaymentResponseSerializer(BaseModel):
    data: dict = {"payments": ResponseSerializer
                  .get_response_serializer("ListPaymentesResponseSerializer")}
    pagination: dict = ResponseSerializer \
        .get_response_serializer("InfoPaginationResponseSerializer")


class DisbursementBankInfoResponseSerializer(BaseModel):
    data: dict = ResponseSerializer \
        .get_response_serializer("InfoSavesuccessfullySaveSerializer")


class DisbursementForgiveResponseSerializer(BaseModel):
    data: dict = ResponseSerializer \
        .get_response_serializer("InfoForgiveSerializer")


class DisbursementPrepaidResponseSerializer(BaseModel):
    data: dict = ResponseSerializer \
        .get_response_serializer("InfoSavesuccessfullySaveSerializer")


class CompaniesDisbursementsResponseSerializer(BaseModel):
    data: list = ResponseSerializer \
        .get_response_serializer("GeneralInfoDisbursement")
    pagination: dict = ResponseSerializer \
        .get_response_serializer("InfoPaginationResponseSerializer")


class CompaniesDisbursementsByStateResponseSerializer(BaseModel):
    data: dict = {"company-name": ResponseSerializer
                  .get_response_serializer(
                      "CompaniesDisbursementsByState")}
    pagination: dict = ResponseSerializer \
        .get_response_serializer("InfoPaginationResponseSerializer")


class CalculatorDisbursementResponseSerializer(BaseModel):
    constants: dict = ResponseSerializer \
        .get_response_serializer("InfoConstantsResponseSerializer")


class CreateDisbursementResponseSerializer(BaseModel):
    id: Optional[str]
    uid: Optional[str]
    uuid_disbursement: Optional[dict] = ResponseSerializer \
        .get_response_serializer("GeneralInfoDisbursement")


class FormsResponseSerializer(BaseModel):
    data: dict = ResponseSerializer \
        .get_response_serializer("InfoSavesuccessfullySaveSerializer")


class CreateCreditLineResponseSerializer(BaseModel):
    uid: str


class GetCreditLineResponseSerializer(BaseModel):
    uuid_product: dict = ResponseSerializer \
        .get_response_serializer("SlugCreditLineResponseSerializer")


class PaymentPlanResponseSerializer(BaseModel):
    data: dict = ResponseSerializer \
        .get_response_serializer("PaymentPlanResponse")


class FindOrCreateContactSerializerResponseSerializer(BaseModel):
    data: dict = ResponseSerializer \
        .get_response_serializer("SlugCreditLineResponseSerializer")


class DisbursementIsActiveResponseSerializer(BaseModel):
    active_disbursements: Optional[dict] = ResponseSerializer \
        .get_response_serializer("GeneralInfoDisbursement")


class DisbursementIsOpenResponseSerializer(BaseModel):
    open_disbursements: Optional[dict] = ResponseSerializer \
        .get_response_serializer("GeneralInfoDisbursement")


class GetDisbursementFiltersResponseSerializer(BaseModel):
    applications: list = ResponseSerializer \
        .get_response_serializer("GeneralInfoDisbursement")
    resume: dict
    product: dict
    credit_line: dict
    pagination: dict = ResponseSerializer \
        .get_response_serializer("InfoPaginationResponseSerializer")
    allstates: list


class DisbursementAmountToPayResponseSerializer(BaseModel):
    data: dict = ResponseSerializer.get_response_serializer(
        "DisbursementAmountToPay"
    )
