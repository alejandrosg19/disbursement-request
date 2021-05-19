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
    contact_bank: BankInfoResponseSerializer
    contact_form: dict


class GeneralInfoAmount(BaseModel):
    amountAllowed: float
    amountEnabled: float
    base: float
    balance: float


class SlugCreditLineResponseSerializer(BaseModel):
    amounts: List[GeneralInfoAmount]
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
    payments: List[ListPaymentesResponseSerializer]


class microcreditoResponseSerializer(BaseModel):
    microcredito: List[ListMicrocreditoResponseSerializer]


class DisbursementPaymentResponseSerializer(BaseModel):
    data: paymentsResponseSerializer
    pagination: InfoPaginationResponseSerializer


class DisbursementBankInfoResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySaveSerializer


class DisbursementForgiveResponseSerializer(BaseModel):
    data: InfoForgiveSerializer


class DisbursementPrepaidResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySaveSerializer


class CompaniesDisbuersementsResponseSerializer(BaseModel):
    data: GeneralInfoDisbursement
    pagination: InfoPaginationResponseSerializer


class CompaniesDisbuersementsByStateResponseSerializer(BaseModel):
    data: microcreditoResponseSerializer
    pagination: InfoPaginationResponseSerializer


class CalculatorResponseSerializer(BaseModel):
    constants: InfoConstantsResponseSerializer


class CreateDisbursementResponseSerializer(BaseModel):
    id: str
    uid: str


class FormsResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySaveSerializer


class CreateCreditLineResponseSerializer(BaseModel):
    uid: str


class GetCreditLineResponseSerializer(BaseModel):
    uuid_credit: SlugCreditLineResponseSerializer


class PaymentPlanResponseSerializer(BaseModel):
    uid: str


class FindOrCreateContactSerializerResponseSerializer(BaseModel):
    data: FindOrCreateContactSerializer


class DisbursementIsActiveResponseSerializer(BaseModel):
    active_disbursements: list
