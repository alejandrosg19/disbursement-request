from pydantic import BaseModel
from typing import List, Dict


class CreateDisbursementSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class PaymentPlanSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class CreateCreditLineSerializer(BaseModel):
    amount: int
    max_quotas_allowed: int


class ApplicationTransitionSerializer(BaseModel):
    startDate: str


class DisbursementAmountToPaySerializer(BaseModel):
    startDate: str


class DisbursementBankInfoSerializer(BaseModel):
    bank_name: str
    account_type: str
    account_num: str


class PrepaidSerializer(BaseModel):
    scope: str
    name: str
    value: str
    description: str
    binded_to: str
    code: str
    meta_info: str


class FindOrCreateContactSerializer(BaseModel):
    general_doc_type_id: int
    doc_nro: int
    email: str
    name: str
    genre: str
    company_id: str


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


class SlugCreditLineResponseSerializer(BaseModel):
    amounts: list = List[GeneralInfoAmount]
    credit_line: str
    is_active: bool
    is_blocked: bool
    line_state: str
    max_quotas_allowed: int


class ListMicrocreditoResponseSerializer(BaseModel):
    uid: str
    state: str
    plan_start_date: str


class paymentsResponseSerializer(BaseModel):
    payments: list = List[ListPaymentesResponseSerializer]


class microcreditoResponseSerializer(BaseModel):
    microcredito: list = List[ListMicrocreditoResponseSerializer]


class DisbursementPaymentResponseSerializer(BaseModel):
    data: dict = paymentsResponseSerializer
    pagination: dict = InfoPaginationResponseSerializer


class DisbursementBankInfoResponseSerializer(BaseModel):
    data: dict = InfoSavesuccessfullySaveSerializer


class DisbursementForgiveResponseSerializer(BaseModel):
    data: dict = InfoForgiveSerializer


class DisbursementPrepaidResponseSerializer(BaseModel):
    data: dict = InfoSavesuccessfullySaveSerializer


class CompaniesDisbursementsResponseSerializer(BaseModel):
    data: dict = GeneralInfoDisbursement
    pagination: dict = InfoPaginationResponseSerializer


class CompaniesDisbursementsByStateResponseSerializer(BaseModel):
    data: dict = microcreditoResponseSerializer
    pagination: dict = InfoPaginationResponseSerializer


class CalculatorResponseSerializer(BaseModel):
    constants: dict = InfoConstantsResponseSerializer


class CreateDisbursementResponseSerializer(BaseModel):
    id: dict
    uid: dict


class FormsResponseSerializer(BaseModel):
    data: dict = InfoSavesuccessfullySaveSerializer


class CreateCreditLineResponseSerializer(BaseModel):
    uid: str


class GetCreditLineResponseSerializer(BaseModel):
    uuid_credit: dict = SlugCreditLineResponseSerializer


class PaymentPlanResponseSerializer(BaseModel):
    uid: str


class FindOrCreateContactSerializerResponseSerializer(BaseModel):
    data: dict = FindOrCreateContactSerializer


class DisbursementIsActiveResponseSerializer(BaseModel):
    active_disbursements: list

