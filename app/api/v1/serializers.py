from pydantic import BaseModel
from typing import Dict, Optional, Any, List


# AUXILIARY CLASSES OF AND RESPONSE BASE CLASSES------------------------------

# GENERAL RESPONSE----------------
class InfoPagination(BaseModel):
    totalRecords: int
    totalPages: int
    perPage: int
    pageNumber: int


class InfoSavesuccessfullySave(BaseModel):
    message: str


class InfoForgive(BaseModel):
    forgivenAmount: float


class BankInfoResponse(BaseModel):
    bank_name: str
    account_type: str
    account_num: str


# AUXILIARY CLASSES----------------
class GeneralInfoAmount(BaseModel):
    amountAllowed: float
    amountEnabled: float
    base: float
    balance: float


class ItemsGetDisbursementFilters(BaseModel):
    states: Optional[str] = ["request-status"]
    disbursed: Optional[str] = ["AAAA-MM-DD", "AAAA-MM-DD"]
    perPage: Optional[int] = 4
    pageNumber: Optional[int] = 1
    withCalculations: Optional[str] = "True or False"
    orderby: Optional[str] = "asc(ej: created_at) desc(ej: -created_at)"


class ProductInfoConstants(BaseModel):
    administracion_constant: Optional[float]
    tecnologia_constant: Optional[float]
    seguro_constant: Optional[float]
    interes_constant: Optional[float]
    iva_constant: Optional[float]


class GeneralInfoConstants(BaseModel):
    administracion_constant: Optional[int]
    tecnologia_constant: Optional[int]
    seguro_constant: Optional[int]
    interes_constant: Optional[int]
    iva_constant: Optional[int]
    periodos_constant: Optional[int]
    capital_constant: Optional[int]


class InfoConstants(BaseModel):
    administracion_constant: Optional[int]
    tecnologia_constant: Optional[int]
    seguro_constant: Optional[int]
    interes_constant: Optional[int]
    iva_constant: Optional[int]


class Infotaxes(BaseModel):
    code: Optional[str]
    name: Optional[str]
    tax: Optional[int]
    base: Optional[int]
    val: Optional[int]


class InfoChargesDetails(BaseModel):
    code: Optional[str]
    name: Optional[str]
    quantity: Optional[int]
    unity_price: Optional[float]
    base: Optional[float]
    discount: Optional[int]
    neto: Optional[float]
    total_taxes: Optional[int]
    total: Optional[int]
    taxes: Optional[List[Infotaxes]]


class ListPaymentes(BaseModel):
    id: int
    application: str
    pay_at: str
    amount: float
    capital: float
    totalCharges: float
    chargesDetail: Optional[List[InfoChargesDetails]]
    balance: int
    paymentGateway: str


class SlugCreditLine(BaseModel):
    amounts: GeneralInfoAmount
    credit_line: str
    is_active: bool
    is_blocked: bool
    line_state: str
    max_quotas_allowed: int
    code: str
    first_application: Optional[Dict[str, str]] = {"plan_start_date": ""}
    product_constants: Optional[ProductInfoConstants]


class GeneralContactBank(BaseModel):
    destination_account_owner_name: Optional[str]
    destination_bank_key: Optional[str]
    destination_bank_name: Optional[str]
    destination_account_type: Optional[str]
    destination_account_num: Optional[str]
    origin_bank_name: Optional[str]
    origin_account_type: Optional[str]
    origin_account_num: Optional[str]


# Quotas Information
class InfoCharges(BaseModel):
    capital: Optional[float]
    interes: Optional[float]
    administracion: Optional[float]
    tecnologia: Optional[float]
    seguro: Optional[float]
    iva: Optional[float]
    cuota: Optional[float] 
    disponible: Optional[float]


class InfoQuotas(BaseModel):
    uuid: Optional[str]
    quota_number: Optional[int]
    charges: Optional[InfoCharges]
    start_date: Optional[str]
    payment_date: Optional[str]
    is_late: Optional[int]
    late_till: Optional[str]


# Calculator config information
class CalcultaorConfigPeriod(BaseModel):
    type: str
    holidays: str


class CalculatorConfigOutput(BaseModel):
    constants: bool
    formulas: bool
    filters: list = ["quota", "total", "payment"]


class CalculatorConfig(BaseModel):
    constants: GeneralInfoConstants
    period: CalcultaorConfigPeriod
    output: CalculatorConfigOutput


# Contact information
class ContactFormsContact(BaseModel):
    cedula: str
    first_name: str
    middle_name: str
    last_name: str
    second_last_name: str
    email: str
    cellphone: int


class ContactFormsContactInfo(BaseModel):
    home_phone: Optional[str]
    address: Optional[str]
    gender: Optional[str]
    live_in: Optional[str]
    born_date: Optional[str]
    document_expedition: Optional[str]
    document_type: Optional[str]
    stratum: int
    civil_status: Optional[str]
    childrens: int
    education_level: Optional[str]
    cellphone_plan: Optional[str]
    vehicle_type: Optional[str]
    vehicle_plate: Optional[str]
    dependents: Optional[int]
    live_with: Optional[list]
    living_at_place: Optional[int]
    informed_by: Optional[str]


class ContactFormsContactWork(BaseModel):
    employee_position: Optional[str]
    employee_position_other: Optional[str]
    company_nit: Optional[str]
    salary_range: Optional[str]
    bank_being_used: Optional[str]
    money_reason: Optional[str]
    actividad_economica: Optional[str]
    economic_sector: Optional[str]


class ContactFormseExtra(BaseModel):
    guarantee: str
    salary: str
    grace_period: int


class ContactForms(BaseModel):
    contact: Optional[ContactFormsContact]
    contact_info: Optional[ContactFormsContactInfo]
    contact_work: Optional[ContactFormsContactWork]
    extra: Optional[ContactFormseExtra]


# Disbursement information
class GeneralInfoDisbursement(BaseModel):
    policies: str
    flow_state: str
    flow_state_reason: str
    plan_start_date: str
    quotas: Optional[InfoQuotas]
    calculator_config: CalculatorConfig
    contact_bank: GeneralContactBank
    contact_forms: Optional[ContactForms]
    principal: int
    periods: int
    period_type: str
    days_late: int
    is_active: bool
    plan_finish_date: Optional[str]
    concept: Optional[str]


class InfoPaginationDisbursement(BaseModel):
    count: int
    lastPage: int
    perPage: int
    currentPage: int
    total: int


# Payment Plan Information
class Item(BaseModel):
    value: float
    bullet_seguro: float
    bullet_fng: float
    cortes: float
    seguro: float
    fng: float
    lastpay: float
    tec: float
    int: float
    date: str


class Mora(BaseModel):
    value: float
    diario: float
    accumulated: float
    cascade: float


class Interes(BaseModel):
    value: float
    accumulated: float
    cascade: float


class Administracion(BaseModel):
    value: float
    accumulated: float
    iva: float
    iva_accumulated: float
    cascade: float
    iva_cascade: float


class Tecnologia(BaseModel):
    value: float
    accumulated: float
    iva: float
    iva_accumulated: float
    cascade: float
    iva_cascade: float


class Seguro(BaseModel):
    value: float
    accumulated: float
    cascade: float


class Capital(BaseModel):
    inicial_periodo: float
    vigente: float
    cuota: float
    vencido: float
    cascade: float


class PaymentPlan(BaseModel):
    capital: float
    interes: float
    administracion: float
    tecnologia: float
    seguro: float
    iva: float
    cuota: float
    disponible: float


class Total(BaseModel):
    mora: float
    administracion: float
    tecnologia: float
    seguro: float


class Day(BaseModel):
    mora: float


class DayPay(BaseModel):
    value: float
    total: float
    date: str
    last_quota: float


class ListConcepts(BaseModel):
    payments: Optional[float]
    item: Optional[Item]
    mora: Optional[Mora]
    cobranza: Optional[float]
    interes: Optional[Interes]
    administracion: Optional[Administracion]
    tecnologia: Optional[Tecnologia]
    seguro: Optional[Seguro]
    saldo: Optional[float]
    capital: Optional[Capital]
    paymentplan: Optional[PaymentPlan]
    total: Optional[Total]
    pago: Optional[Dict[str, float]] = {"0": 2}
    day: Optional[Day]
    daypay: Optional[DayPay]


class PaymentPlanResponse(BaseModel):
    numbers: Optional[List[ListConcepts]]


# Disbursement amount to pay
class DisbursementAmountToPayToPay(BaseModel):
    value: int
    total: int
    date: str
    last_quota: int


class DisbursementAmountStillOwed(BaseModel):
    chargesDetails: list


class DisbursementAmountToPayCreditEnum(BaseModel):
    num: ListConcepts


class DisbursementAmountToPayCredit(BaseModel):
    credit: ListConcepts
    to_pay: DisbursementAmountToPayToPay
    still_owed: DisbursementAmountStillOwed


class DisbursementAmountToPay(BaseModel):
    application: Optional[GeneralInfoDisbursement]
    result: DisbursementAmountToPayCredit


# Get disbursement filter
class DisbursementFilterChargesDetail(BaseModel):
    code: str
    name: str
    quantity: int
    unity_price: int
    base: int
    discount: int
    neto: int
    total_taxes: int
    total: int


class DisbursementFilterPaymentOndb(BaseModel):
    id: int
    pay_at: str
    amount: str
    capital: str
    total_charges: str
    charges_detail: List[DisbursementFilterChargesDetail]
    balance: int
    paymentGateway: str


class DisbursementFilterExtraCharges(BaseModel):
    name: str
    value: str
    description: str
    code: int
    binded_to: str
    meta_info: str


class DisbursementFilterTodayToPay(BaseModel):
    value: Optional[float]
    total: Optional[float]
    date: Optional[str]
    last_quota: Optional[float]


class DisbursementFilterResume(BaseModel):
    last_quota: float
    total: float
    value: float
    meta: ListConcepts


# DATA VALIDATOR TO SEND-------------------------------------------------------
class CreateDisbursementSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class UpdateCalculatorDisbursementSerializer(BaseModel):
    constants: GeneralInfoConstants


class UpdateContactDisbursementSerializer(BaseModel):
    forms: ContactForms


class PaymentPlanSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class CreateCreditLineSerializer(BaseModel):
    amount: int
    max_quotas_allowed: int
    code: Optional[str]
    product_configuration_id: str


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


# API RESPONSE--------------------------------------
class ApplicationTransitionResponseSerializer(BaseModel):
    id: str
    uid: str


class ListMicrocreditoResponseSerializer(BaseModel):
    uid: str
    state: str
    plan_start_date: str


class PaymentsResponseSerializer(BaseModel):
    payments: List[ListPaymentes]


class MicrocreditoResponseSerializer(BaseModel):
    microcredito: List[ListMicrocreditoResponseSerializer]


class DisbursementPaymentList(BaseModel):
    payments: Optional[List[ListPaymentes]]
    pagination: InfoPagination


class DisbursementPaymentResponseSerializer(BaseModel):
    data: DisbursementPaymentList


class DisbursementBankInfoResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave


class DisbursementForgiveResponseSerializer(BaseModel):
    data: InfoForgive


class DisbursementPrepaidResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave


class CompaniesDisbursementsResponseSerializer(BaseModel):
    data: GeneralInfoDisbursement
    pagination: InfoPagination


class CompaniesDisbursementsByStateCompanyName(BaseModel):
    company_model: ListMicrocreditoResponseSerializer


class CompaniesDisbursementsByStateResponseSerializer(BaseModel):
    data: CompaniesDisbursementsByStateCompanyName
    pagination: InfoPagination


class CalculatorDisbursementResponseSerializer(BaseModel):
    constants: InfoConstants


class CreateDisbursementResponseSerializer(BaseModel):
    uuid_disbursement: Optional[GeneralInfoDisbursement]


class FormsResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave


class CreateCreditLineResponseSerializer(BaseModel):
    uid: str


class GetCreditLineResponseSerializer(BaseModel):
    uuid_product: Optional[SlugCreditLine]


class PaymentPlanResponseSerializer(BaseModel):
    data: PaymentPlanResponse


class FindOrCreateContactSerializerResponseSerializer(BaseModel):
    data: SlugCreditLine


class DisbursementIsActiveIsOpen(BaseModel):
    uuid: Optional[GeneralInfoDisbursement]


class DisbursementIsActiveResponseSerializer(BaseModel):
    active_disbursements: Optional[DisbursementIsActiveIsOpen]


class DisbursementIsOpenResponseSerializer(BaseModel):
    open_disbursements: Optional[DisbursementIsActiveIsOpen]


class GetDisbursementFilters(BaseModel):
    application: Optional[GeneralInfoDisbursement]
    paymentOndb: Optional[DisbursementFilterPaymentOndb]
    extra_charges: Optional[List[DisbursementFilterExtraCharges]]
    paymentPlan: Optional[PaymentPlanResponse]
    paymentsDone: Optional[list]
    todayToPay: Optional[DisbursementFilterTodayToPay]
    chargesBeingCharged: Optional[ListConcepts]


class GetDisbursementFiltersResponseSerializer(BaseModel):
    applications: Optional[List[Optional[GetDisbursementFilters]]]
    resume: Optional[DisbursementFilterResume]
    pagination: Optional[InfoPaginationDisbursement]


class DisbursementAmountToPayResponseSerializer(BaseModel):
    data: DisbursementAmountToPay


class FindOrCreateContactResponseSerializer(BaseModel):
    data: Dict[str, str] = {"id": "str"}


class DisbursementProofResponseSerializer(BaseModel):
    path: Optional[str]
