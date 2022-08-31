from datetime import date
from typing import Any, Optional, List
from pydantic import BaseModel, Field
from app.api.v1.messages_handler import message_handler
from app.core.serializers.payments_plan_info import DayPay, ListConcepts, PaymentPlanResponse, RedeableCharges
from app.core.serializers.shared import ContactForms, GeneralContactBank, InfoChargesDetail, InfoConstants


class InfoCharges(BaseModel):
    capital: Optional[float] = Field(
        None,
        example=250000,
        description="Capital value of the quota")
    cuota: Optional[float] = Field(
        None,
        example=309229,
        description="Total value of the quota")


class InfoQuotas(BaseModel):
    uuid: Optional[str] = Field(
        None,
        example="eb002a07-dc4b-49c0-9c86-0c5766825fdd",
        description="Unique quota identifier")
    quota_number: Optional[int] = Field(
        None,
        example=1,
        description="Quota number")
    charges: Optional[InfoCharges]
    start_date: Optional[str] = Field(
        None,
        example="2021-07-01",
        description="Dues payment start date")
    payment_date: Optional[str] = Field(
        None,
        example="2021-07-31",
        description="Last payment date")
    is_late: Optional[int] = Field(
        None,
        example=0,
        description="Quota status: null -> not paid but not in arrears,"
        "0 -> fee paid, 1 -> fee in arrears.")
    late_till: Optional[str] = Field(
        None,
        example="2021-08-04",
        description="Late date the quota was paid")


class GeneralInfoConstants(BaseModel):
    administracion_constant: Optional[int] = Field(
        None,
        example=160000,
        description="Value to pay of the constant administration")
    tecnologia_constant: Optional[int] = Field(
        None,
        example=800,
        description="Value to pay of the constant technology")
    seguro_constant: Optional[int] = Field(
        None,
        example=44.9,
        description="Value to pay of the constant insurance")
    interes_constant: Optional[int] = Field(
        None,
        example=0.25,
        description="Value to pay of the constant interest")
    iva_constant: Optional[int] = Field(
        None,
        example=0.10,
        description="Value to pay of the constant periods")
    periodos_constant: Optional[int] = Field(
        None,
        example=0,
        description="Value to pay of the constant iva_constant")
    capital_constant: Optional[int] = Field(
        None,
        example=0,
        description="Value to pay of the constant capital")


class CalculatorConfigPeriod(BaseModel):
    type: str = Field(
        None,
        example="month",
        description="Period type")
    holidays: str = Field(
        None,
        example="holidays",
        description="Holidays")


class CalculatorConfigOutput(BaseModel):
    constants: bool = Field(
        None,
        example=True,
        description="Constant flag")
    formulas: bool = Field(
        None,
        example=True,
        description="Formulas flag")
    filters: list = Field(
        None,
        example=["quota", "total", "payment"],
        description="Filter list")


class CalculatorConfig(BaseModel):
    constants: GeneralInfoConstants
    period: CalculatorConfigPeriod
    output: CalculatorConfigOutput


class GeneralInfoDisbursement(BaseModel):
    uid: str = Field(
        None,
        example="101008982",
        description=message_handler('DISBURSEMENT_IDENTIFIER'))
    uuid: str = Field(
        None,
        example="53c63eb6-d6b2-48e1-aa29-3c2b914d3215",
        description=message_handler('DISBURSEMENT_IDENTIFIER'))
    policies: str = Field(
        None,
        example={'insurance_name': 'panamerican'},
        description="we need that products api give us this key")
    flow_state: str = Field(
        None,
        example="request-init",
        description="State in which the disbursement is located")
    flow_state_reason: str = Field(
        None,
        example="disbursement request creation",
        description="Reason why the disbursement is in that state")
    plan_start_date: str = Field(
        None,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))
    quotas: Optional[List[InfoQuotas]]
    calculator_config: Optional[CalculatorConfig]
    contact_bank: GeneralContactBank
    contact_forms: Optional[ContactForms]
    concept: Optional[str] = Field(
        None,
        example="Example concept",
        description="Concept")
    principal: int = Field(
        None,
        example=500000,
        description=message_handler('TOTAL_DISBURSEMENT_VALUE'))
    original_principal: int = Field(
        None,
        example=500000,
        description="Initial total disbursement amount")
    periods: int = Field(
        None,
        example=2,
        description=message_handler('AMOUNT_QUOTAS'))
    period_type: str = Field(
        None,
        example="month",
        description="Payment period")
    days_late: int = Field(
        None,
        example=0,
        description="Days past due")
    is_active: bool = Field(
        None,
        example=True,
        description="Disbursement status flag")
    plan_finish_date: Optional[str] = Field(
        None,
        example="2021-09-22",
        description="Disbursement payment plan end date")


class CreateDisbursementSerializer(BaseModel):
    principalAmount: str = Field(
        ...,
        example=500000,
        description="Value of the loan to be disbursed")
    numberOfPeriods: int = Field(
        ...,
        example=2,
        description="Number of disbursement installments",
        ge=1)
    startDate: date = Field(
        ...,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))
    concept: str = Field(
        ...,
        example="Example concept",
        description="Concept by which the disbursement is created")


class CreateDisbursementResponseSerializer(BaseModel):
    uuid_disbursement: Optional[GeneralInfoDisbursement]


class DisbursementIsActiveIsOpen(BaseModel):
    uuid: Optional[GeneralInfoDisbursement]


class DisbursementIsActiveResponseSerializer(BaseModel):
    active_disbursements: Optional[DisbursementIsActiveIsOpen]


class DisbursementIsOpenResponseSerializer(BaseModel):
    open_disbursements: Optional[DisbursementIsActiveIsOpen]


class UpdateCalculatorDisbursementSerializer(BaseModel):
    constants: InfoConstants


class CalculatorDisbursementResponseSerializer(BaseModel):
    constants: InfoConstants


class UpdateContactDisbursementSerializer(BaseModel):
    forms: ContactForms


class DisbursementFilterPaymentOndb(BaseModel):
    id: int = Field(
        None,
        example=27391,
        description="Payment identifier")
    pay_at: str = Field(
        None,
        example="2021-07-20",
        description="Date the payment was made")
    amount: str = Field(
        None,
        example="180805.0",
        description="Mont paid")
    capital: str = Field(
        None,
        example="100000.0",
        description="Value of the payment destined to capital")
    total_charges: str = Field(
        None,
        example="82446.73",
        description="Value of the payment destined to charges")
    charges_detail: List[InfoChargesDetail]
    balance: int = Field(
        None,
        example=6261.9,
        description="Balance")
    paymentGateway: str = Field(
        None,
        example="PayU PSE Credicorp",
        description="Payment method")


class TaxesPrepaidSeliazer(BaseModel):
    code: str = Field(
        None,
        example="ALIATU_COMMISSION_IVA",
        description="")
    name: str = Field(
        None,
        example="COMISION_ALIATU_IVA",
        description="")
    tax: float = Field(
        None,
        example=19,
        description="")
    type: str = Field(
        None,
        example="percentage",
        description="")
    val: str = Field(
        None,
        example=570,
        description="")


class PrepaidSerializer(BaseModel):
    name: str = Field(
        None,
        example="COMISION_ALIATU",
        description="")
    value: int = Field(
        None,
        example=1.5,
        description="")
    description: str = Field(
        None,
        example="Comisión aliatu",
        description="Description prepaid")
    code: str = Field(
        None,
        example="ALIATU_COMMISSION",
        description="")
    binded_to: str = Field(
        None,
        example="binded_to",
        description="")
    meta_info: str = Field(
        None,
        example="meta_info",
        description="")
    amount: float = Field(
        None,
        example=3000,
        description="")
    total_taxes: float = Field(
        None,
        example=570,
        description="")
    taxes: Optional[List[TaxesPrepaidSeliazer]]


class GetDisbursementFilters(BaseModel):
    disbursement: Optional[GeneralInfoDisbursement]
    paymentOndb: Optional[List[DisbursementFilterPaymentOndb]]
    extra_charges: Optional[List[PrepaidSerializer]]
    paymentPlan: Optional[PaymentPlanResponse]
    paymentsDone: Optional[PaymentPlanResponse]
    todayToPay: Optional[DayPay]
    chargesBeingCharged: Optional[ListConcepts]


class ListMeta(BaseModel):
    last_quota_capital: float = Field(
        None,
        example=0.0,
        description="Last installment paid to capital"
    )
    quota_capital: float = Field(
        None,
        example=500000.0,
        description="Amount to pay current fee"
    )
    total_capital: float = Field(
        None,
        example=500000.0,
        description="Total to pay to capital"
    )
    redeable_charges: Optional[RedeableCharges]


class DisbursementFilterResume(BaseModel):
    last_quota: float = Field(
        None,
        example=0.0,
        description="Value in arrears")
    total: float = Field(
        None,
        example=500000.0,
        description="Total value to be paid")
    value: float = Field(
        None,
        example=500000.0,
        description="Value payable to date")
    meta: Optional[ListMeta]


class InfoPaginationDisbursement(BaseModel):
    count: int = Field(
        None,
        example=1,
        description="Number of pages")
    lastPage: int = Field(
        None,
        example=1,
        description="Last pages")
    perPage: int = Field(
        None,
        example=1,
        description="Amount of data per page")
    currentPage: int = Field(
        None,
        example=1,
        description="Current page you are on")
    total: int = Field(
        None,
        example=2,
        description="Total data")


class GetDisbursementFiltersResponseSerializer(BaseModel):
    disbursements: Optional[List[Optional[GetDisbursementFilters]]]
    resume: Optional[DisbursementFilterResume]
    pagination: Optional[InfoPaginationDisbursement]


class ItemsGetDisbursementFilters(BaseModel):
    states: Optional[Any] = Field(
        None,
        example=["request-status"],
        description=message_handler('STATE_FILTER'))
    disbursed: Optional[Any] = Field(
        None,
        example=["AAAA-MM-DD", "AAAA-MM-DD"],
        description="Date filter, Start date to end date")
    perPage: Optional[int] = Field(
        None,
        example=1,
        description=message_handler('AMOUNT_PER_PAGE'))
    pageNumber: Optional[int] = Field(
        None,
        example=1,
        description=message_handler('SEARCH_PAGE_NUMBER'))
    withCalculations: Optional[str] = Field(
        None,
        example="True or False",
        description="True if you want to consult calculator and see payment"
        "plan, payments made and others")
    dabtDate: Optional[str] = Field(
        None,
        example="AAAA-MM-DD",
        description="Date to where you want to calculate the debt")
    orderBy: Optional[str] = Field(
        None,
        example="asc(ej: created_at) desc(ej: -created_at)",
        description="Organize information ascending or descending")
    checkStatesInCal: Optional[str] = Field(
        None,
        example="True or False",
        description=(
            "True: consult the calculator for the debt and payment plan of the"
            "disbursements in all the states. False(default): Query a"
            "calculator for only disbursements in the disbursed state."))


class GeneralContact(BaseModel):
    updated_at: Optional[date] = Field(
        None,
        example="2022-02-15",
        description="Contact update date")
    created_at: Optional[date] = Field(
        None,
        example="2021-01-15",
        description="Contact creation date")
    document: str = Field(
        None,
        example="12334895675",
        description=message_handler('CONTACT_IDENTIFIER_NUMBER'))
    uuid: str = Field(
        None,
        example="1ddc4f6e-f31d-40ea-a2e3-2eef75812d57",
        description=message_handler('DISBURSEMENT_UUID'))
    email: str = Field(
        None,
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'))
    name: str = Field(
        None,
        example="Test Name",
        description="Contact second last name")


class GeneralInfoAllDisbursement(BaseModel):
    plan_start_date: str = Field(
        None,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))
    principal: int = Field(
        None,
        example=500000,
        description=message_handler('TOTAL_DISBURSEMENT_VALUE'))
    periods: int = Field(
        None,
        example=2,
        description=message_handler('AMOUNT_QUOTAS'))
    credit_request_id: Optional[str] = Field(
        ...,
        example="529943761",
        description="identification number of the credit line configuration")
    contact: GeneralContact


class GetAllDisbursementResponseSerializer(BaseModel):
    disbursement: Optional[GeneralInfoAllDisbursement]
    pagination: InfoPaginationDisbursement


class ItemsGetAllDisbursementFilters(BaseModel):
    states: Optional[Any] = Field(
        None,
        example=["request-status"],
        description=message_handler('STATE_FILTER'))
    perPage: Optional[int] = Field(
        None,
        example=1,
        description=message_handler('AMOUNT_PER_PAGE'))
    pageNumber: Optional[int] = Field(
        None,
        example=1,
        description=message_handler('SEARCH_PAGE_NUMBER'))
    contact_id: Optional[str] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter to search contact")
    is_active: bool = Field(
        None,
        example=True,
        description=message_handler('ACTIVE_CREDIT_LINE_STATUS'))
    credit_line: Optional[str] = Field(
        None,
        example="101449965439",
        description="Filter to find credit line by uid")
    credit_request: str = Field(
        None,
        example="2319244433",
        description="Credit application identification code")