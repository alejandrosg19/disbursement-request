from enum import Enum
from datetime import date
from pydantic import BaseModel, Field
from typing import Dict, Optional, List, Any
from app.api.v1.messages_handler import message_handler
from app.core.serializers.disbursements import GeneralInfoDisbursement, InfoPaginationDisbursement
from app.core.serializers.payments_plan_info import DayPay, ListConcepts, PaymentPlanResponse
from app.core.serializers.shared import ContactForms, GeneralContactBank, InfoChargesDetail, InfoSavesuccessfullySave


# AUXILIARY CLASSES OF AND RESPONSE BASE CLASSES------------------------------


# ENUMS---------------------------
class EnumDocumentType(str, Enum):
    cc = "CC"
    ti = "TI"
    ce = "CE"
    pa = "PA"
    nit = "NIT"


class CreditLinesRequestsType(str, Enum):
    INCREASE = "increase"
    DECREASE = "decrease"


class CreditLinesRequestsStatus(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"


# GENERAL RESPONSE----------------
class InfoPagination(BaseModel):
    totalRecords: int = Field(
        None,
        example=2,
        description="Total number of records")
    totalPages: int = Field(
        None,
        example=1,
        description="Total number of pages")
    perPage: int = Field(
        None,
        example=3,
        description="Number of records per page")
    pageNumber: int = Field(
        None,
        example=3,
        description="Page number")


class BadRequestSerializer(BaseModel):
    date: str = Field(
        None,
        example="2021-12-02 10:10:02"
    )
    status_code: str = Field(
        None,
        example="403"
    )
    message: str = Field(
        None,
        example="credit line not found"
    )


""" class InfoSavesuccessfullySave(BaseModel):
    message: str = Field(
        None,
        example="data saved successfully",
        description="The information has been saved successfully")
 """

class InfoForgive(BaseModel):
    forgivenAmount: float = Field(
        None,
        example="10000",
        description="forgiven amount")


# AUXILIARY CLASSES----------------
class GeneralInfoAmount(BaseModel):
    amountAllowed: float = Field(
        None,
        example=1000000.0,
        description="Amount of access allowed")
    amountEnabled: float = Field(
        None,
        example=1000000.0,
        description="Enabled amount of the allowed that can be accessed")
    base: float = Field(
        None,
        example=1000000.0,
        description="Amount requested first time")
    balance: float = Field(
        None,
        example=0.0,
        description=message_handler('AMOUNT_NOT_PAID'))


""" class ItemsGetDisbursementFilters(BaseModel):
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
            "calculator for only disbursements in the disbursed state.")) """


""" class ItemsGetAllDisbursementFilters(BaseModel):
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
        description="Credit application identification code") """


class ItemsGetDisbursementCompanyFilters(BaseModel):
    perPage: Optional[int] = Field(
        None,
        example=1,
        description=message_handler('AMOUNT_PER_PAGE'))
    pageNumber: Optional[int] = Field(
        None,
        example=1,
        description=message_handler('SEARCH_PAGE_NUMBER'))
    state: Optional[Any] = Field(
        None,
        example="request-init",
        description=message_handler('STATE_FILTER'))
    product: Optional[Any] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter by product")
    orderBy: Optional[str] = Field(
        None,
        example="asc(ej: created_at) desc(ej: -created_at)",
        description="Organize information ascending or descending")


class ItemsGetLineFilters(BaseModel):
    product: Optional[str] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter to search product")
    credit_line: Optional[str] = Field(
        None,
        example="101449965439",
        description="Filter to find credit line by uid")


class ItemsGetTransactionFilters(BaseModel):
    date_from: Optional[str] = Field(
        None,
        example="AAAA-MM",
        description="Filter date from")
    date_to: Optional[str] = Field(
        None,
        example="AAAA-MM",
        description="Filter date to")

    type_transactions: Optional[str] = Field(
        None,
        example="payment,disbursement",
        description="Filter to find type of transaction")

    disbursement_number: Optional[str] = Field(
        None,
        example="11212121",
        description="Filter by disbursement number")

    product_uuid: Optional[str] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter to search product")

    contact_id: Optional[str] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter to search contact")

    credit_line_uid: Optional[str] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter to search credit_line")

    exact_date: Optional[str] = Field(
        None,
        example="AAAA-MM",
        description="Filter by exact_date")

    disbursement_state: Optional[str] = Field(
        None,
        example="AAAA-MM",
        description="Filter by disbursement_state")


class ItemsGetCreditLinesRequestFilters(BaseModel):
    uid: Optional[str] = Field(
        None,
        example="11122291",
        description="uid request")
    email: Optional[str] = Field(
        None,
        example="test@hotmail.com",
        description="Filter date to")

    type_request: Optional[str] = Field(
        None,
        example="increase",
        description="increase or decrease")

    status: Optional[str] = Field(
        None,
        example="pending",
        description="pending,  accepted or rejected")

    credit_line_uid: Optional[str] = Field(
        None,
        example="11212",
        description="credit line uid")


""" class GeneralInfoConstants(BaseModel):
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
 """

""" class InfoConstants(BaseModel):
    administracion_constant: Optional[int] = Field(
        ...,
        example=160000,
        description="Value to pay of the constant administration")
    seguro_constant: Optional[int] = Field(
        ...,
        example=44.9,
        description="Value to pay of the constant insurance")
    interes_constant: Optional[int] = Field(
        ...,
        example=0.25,
        description="Value to pay of the constant interest")
    iva_constant: Optional[int] = Field(
        ...,
        example=0.10,
        description="Value to pay of the constant periods") """


class SlugCreditLine(BaseModel):
    amounts: GeneralInfoAmount
    credit_line: str = Field(
        None,
        example="101499194971",
        description="Credit line identifier")
    is_active: bool = Field(
        None,
        example=True,
        description=message_handler('ACTIVE_CREDIT_LINE_STATUS'))
    is_blocked: bool = Field(
        None,
        example=False,
        description=message_handler('ACTIVE_CREDIT_LINE_STATUS'))
    line_state: str = Field(
        None,
        example="allowed",
        description="Description of the status of the credit line")
    max_quotas_allowed: int = Field(
        None,
        example=10,
        description="Maximum amount of quotas allowed")


""" class GeneralContactBank(BaseModel):
    destination_account_owner_name: Optional[str] = Field(
        None,
        example="Camilo",
        description="Destination account owner name")
    destination_bank_key: Optional[str] = Field(
        None,
        example="33",
        description="Destination bank key")
    destination_bank_name: Optional[str] = Field(
        None,
        example="Bancolombia",
        description="Destination bank name")
    destination_account_type: Optional[str] = Field(
        None,
        example="Ahorro",
        description="Destination account type")
    destination_account_num: Optional[str] = Field(
        None,
        example="123456",
        description="Destination account number")
    origin_bank_name: Optional[str] = Field(
        None,
        example="Bancolombia",
        description="Origin bank name")
    origin_account_type: Optional[str] = Field(
        None,
        example="Ahorros",
        description="Origin account type")
    origin_account_num: Optional[str] = Field(
        None,
        example="123429",
        description="Origin account number") """


""" class GeneralContact(BaseModel):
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
        description="Contact second last name") """


# Quotas Information
""" class InfoCharges(BaseModel):
    capital: Optional[float] = Field(
        None,
        example=250000,
        description="Capital value of the quota")
    cuota: Optional[float] = Field(
        None,
        example=309229,
        description="Total value of the quota") """

""" 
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
        description="Late date the quota was paid") """


# Calculator config information
""" class CalculatorConfigPeriod(BaseModel):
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
        description="Filter list") """


""" class CalculatorConfig(BaseModel):
    constants: GeneralInfoConstants
    period: CalculatorConfigPeriod
    output: CalculatorConfigOutput """


# Contact information
""" class ContactFormsContact(BaseModel):
    cedula: str = Field(
        None,
        example="1022399900",
        description=message_handler('CONTACT_IDENTIFIER_NUMBER'))
    first_name: str = Field(
        None,
        example="Camilo",
        description="Contact first name")
    middle_name: str = Field(
        None,
        example="Andres",
        description="Contact middle name")
    last_name: str = Field(
        None,
        example="Peña",
        description="Contact last name")
    second_last_name: str = Field(
        None,
        example="Nieto",
        description="Contact second last name")
    email: str = Field(
        None,
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'))
    cellphone: int = Field(
        None,
        example=3138303314,
        description="Contact cell phone number") """


""" class ContactFormsContactInfo(BaseModel):
    home_phone: Optional[str] = Field(
        None,
        example="4567883",
        description="Contact home phone number")
    address: Optional[str] = Field(
        None,
        example="Calle 5C #69C-26",
        description="Contact address")
    gender: Optional[str] = Field(
        None,
        example="M",
        description="Contact gender")
    live_in: Optional[str] = Field(
        None,
        example="Bogotá D.C., Bogotá D.C.",
        description="City where the contact lives")
    born_date: Optional[date] = Field(
        None,
        example="1995-01-11",
        description="Contact date of birth")
    document_expedition: Optional[date] = Field(
        None,
        example="2013-01-15",
        description="Contact document issue date")
    document_type: Optional[EnumDocumentType] = Field(
        None,
        example="CC",
        description="Document type")
    stratum: int = Field(
        None,
        example=3,
        description="Social stratum where the contact lives",
        ge=1,
        le=6)
    civil_status: Optional[str] = Field(
        None,
        example="Soltero (a)",
        description="Marital status of contact")
    childrens: int = Field(
        None,
        example=0,
        description="Number of children owned by the contact",
        ge=0)
    education_level: Optional[str] = Field(
        None,
        example="Posgrado - Especialización",
        description="Education level of the contact")
    cellphone_plan: Optional[str] = Field(
        None,
        example="Pospago",
        description="contact cell phone payment plan")
    vehicle_type: Optional[str] = Field(
        None,
        example="Ninguno",
        description="Type of vehicle that owns the contact")
    vehicle_plate: Optional[str] = Field(
        None,
        example="null",
        description="License plates of the contact vehicle")
    dependents: Optional[int] = Field(
        None,
        example=0,
        description="Number of people in charge of the contact",
        ge=0)
    live_with: Optional[list] = Field(
        None,
        example=["Padres", "Hermanos"],
        description="Relatives living with the contact")
    living_at_place: Optional[int] = Field(
        None,
        example=5,
        description="Number of people living in the place of contact")
    informed_by: Optional[str] = Field(
        None,
        example="Amigo",
        description="Informed by") """


""" class ContactFormsContactWork(BaseModel):
    employee_position: Optional[str] = Field(
        None,
        example="Otro",
        description="Contact job title")
    employee_position_other: Optional[str] = Field(
        None,
        example="Optómetra",
        description="Contact job title")
    company_nit: Optional[str] = Field(
        None,
        example="1234759-3",
        description="NIT of the company you work for")
    salary_range: Optional[str] = Field(
        None,
        example="Más de 4'500.000",
        description="Salary range")
    bank_being_used: Optional[str] = Field(
        None,
        example="Davivienda",
        description="Bank using")
    money_reason: Optional[str] = Field(
        None,
        example="Personal daily expenses",
        description="Personal daily")
    actividad_economica: Optional[str] = Field(
        None,
        example="Independiente",
        description="Economic activity in which it engages")
    economic_sector: Optional[str] = Field(
        None,
        example="Administración pública y defensa,"
        "educación y atención de la salud humana",
        description="Economic sector in which it operates") """


""" class ContactFormseExtra(BaseModel):
    guarantee: str = Field(
        None,
        example="0006558608",
        description="Guarantee")
    salary: str = Field(
        None,
        example="837150",
        description="Salary value")
    grace_period: int = Field(
        None,
        example=98,
        description="Grace period") """


""" class ContactForms(BaseModel):
    contact: Optional[ContactFormsContact]
    contact_info: Optional[ContactFormsContactInfo]
    contact_work: Optional[ContactFormsContactWork]
    extra: Optional[ContactFormseExtra] """


# Disbursement information
class InfoDisbursementWithProductVersion(BaseModel):
    uid: str = Field(
        None,
        example="361292011",
        description=message_handler('DISBURSEMENT_IDENTIFIER'))
    uuid: str = Field(
        None,
        example="1ddc4f6e-f31d-40ea-a2e3-2eef75812d57",
        description=message_handler('DISBURSEMENT_UUID'))
    created_at: str = Field(
        None,
        example="2021-10-10",
        description="Disbursement creation date")
    contact_document: str = Field(
        None,
        example="12334895675",
        description=message_handler('CONTACT_IDENTIFIER_NUMBER'))
    product_id: str = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Product identifier")
    flow_state: str = Field(
        None,
        example="request-init",
        description="State in which the disbursement is located")
    version: int = Field(
        None,
        example=3,
        description="Version product")
    period_type: str = Field(
        None,
        example="month",
        description="Payment period")
    periods: int = Field(
        None,
        example=2,
        description=message_handler('AMOUNT_QUOTAS'))
    principal: int = Field(
        None,
        example=500000,
        description=message_handler('TOTAL_DISBURSEMENT_VALUE'))
    plan_start_date: str = Field(
        None,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))
    plan_finish_date: Optional[str] = Field(
        None,
        example="2021-09-22",
        description="Disbursement payment plan end date")
    is_active: bool = Field(
        None,
        example=True,
        description="Disbursement status flag")
    contact_bank: GeneralContactBank
    contact_forms: Optional[ContactForms]
    credit_request_code: str = Field(
        None,
        example="2319244433",
        description="Credit application identification code")


""" class GeneralInfoDisbursement(BaseModel):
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
        description="Disbursement payment plan end date") """


""" class GeneralInfoAllDisbursement(BaseModel):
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
    contact: GeneralContact """


""" class InfoPaginationDisbursement(BaseModel):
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
 """

""" # Payment Plan Information
class Item(BaseModel):
    value: float = Field(
        None,
        example=30.0,
        description="Total value per concept")
    bullet_seguro: float = Field(
        None,
        example=30.0,
        description="Value for the concept of bullet_seguro")
    bullet_fng: float = Field(
        None,
        example=0.0,
        description="Value for the concept of bullet_fng")
    cortes: float = Field(
        None,
        example=0.0,
        description="Value for the concept of cortes")
    seguro: float = Field(
        None,
        example=10.0,
        description="Value for the concept of seguro")
    fng: float = Field(
        None,
        example=1.0,
        description="Value for the concept of fng")
    lastpay: float = Field(
        None,
        example=30.0,
        description="Value for the concept of lastpay")
    tec: float = Field(
        None,
        example=30.0,
        description="Value for the concept of technology")
    int: float = Field(
        None,
        example=30.0,
        description="Value for the concept of int")
    date: str = Field(
        None,
        example="2021-07-29",
        description="Date of payment")


class Mora(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Total value for delinquency")
    diario: float = Field(
        None,
        example=0.0,
        description="Daily value by concept")
    accumulated: float = Field(
        None,
        example=0.0,
        description="Accumulated delinquency value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class Interes(BaseModel):
    value: float = Field(
        None,
        example=315.64,
        description="Total value for Interests")
    accumulated: float = Field(
        None,
        example=9384.63,
        description="Accumulated interest value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class Administracion(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Total value for administration")
    accumulated: float = Field(
        None,
        example=16000,
        description="Accumulated administration value")
    iva: float = Field(
        None,
        example=0.0,
        description="IVA value for administration")
    iva_accumulated: float = Field(
        None,
        example=3040.0,
        description="Cumulative IVA value per administration")
    cascade: float = Field(
        None,
        example=0.0,
        description="")
    iva_cascade: float = Field(
        None,
        example=0.0,
        description="")


class Tecnologia(BaseModel):
    value: float = Field(
        None,
        example=800.0,
        description="Total value for Technology")
    accumulated: float = Field(
        None,
        example=24000.0,
        description="Accumulated Technology value")
    iva: float = Field(
        None,
        example=152.0,
        description="IVA value for Technology")
    iva_accumulated: float = Field(
        None,
        example=4560.0,
        description="Cumulative IVA value per Technology")
    cascade: float = Field(
        None,
        example=0.0,
        description="")
    iva_cascade: float = Field(
        None,
        example=0.0,
        description="")


class Seguro(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Total value for insurance")
    accumulated: float = Field(
        None,
        example=2245.0,
        description="Accumulated insurance value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class Capital(BaseModel):
    inicial_periodo: float = Field(
        None,
        example=509068.99,
        description="Initial period value")
    vigente: float = Field(
        None,
        example=500000.00,
        description="Current value")
    cuota: float = Field(
        None,
        example=250000.0,
        description="Value of each installment")
    vencido: float = Field(
        None,
        example=0.0,
        description="Overdue value")
    cascade: float = Field(
        None,
        example=0.0,
        description="")


class PaymentPlan(BaseModel):
    capital: float = Field(
        None,
        example=250000.0,
        description="Value to capital")
    interes: float = Field(
        None,
        example=9384.63,
        description="Value for the concept of interes")
    administracion: float = Field(
        None,
        example=16000.0,
        description="Value for the concept of administration")
    tecnologia: float = Field(
        None,
        example=24000.0,
        description="Value for the concept of technology")
    seguro: float = Field(
        None,
        example=2245.0,
        description="Value for the concept of insurance")
    iva: float = Field(
        None,
        example=7600.0,
        description="Value for the concept of iva")
    cuota: float = Field(
        None,
        example=309229.63,
        description="Value to quota")
    disponible: float = Field(
        None,
        example=250000.0,
        description="Value available to pay")


class Total(BaseModel):
    mora: float = Field(
        None,
        example=0.0,
        description="Total value for concept of interest")
    administracion: float = Field(
        None,
        example=19040.0,
        description="Total value for concept of administration")
    tecnologia: float = Field(
        None,
        example=28560.0,
        description="Total value for concept of technology")
    seguro: float = Field(
        None,
        example=2245.0,
        description="Total value for concept of insurance")


class Day(BaseModel):
    mora: float = Field(
        None,
        example=0.0,
        description="value mora")


class DayPay(BaseModel):
    value: float = Field(
        None,
        example=309229.63,
        description="Amount to be paid")
    total: float = Field(
        None,
        example=559229.63,
        description="Total amount to pay")
    date: str = Field(
        None,
        example="2021-07-29",
        description="Payment date")
    last_quota: float = Field(
        None,
        example=0.0,
        description="Amount to pay for arrears") """


""" class ListConcepts(BaseModel):
    payments: Optional[float] = Field(
        None,
        example=0.0,
        description="Value of payments made")
    item: Optional[Item]
    mora: Optional[Mora]
    cobranza: Optional[float] = Field(
        None,
        example=0.0,
        description="")
    interes: Optional[Interes]
    administracion: Optional[Administracion]
    tecnologia: Optional[Tecnologia]
    seguro: Optional[Seguro]
    saldo: Optional[float] = Field(
        None,
        example=0.0,
        description="Balance pending to pay")
    capital: Optional[Capital]
    paymentplan: Optional[PaymentPlan]
    total: Optional[Total]
    pago: Optional[Dict[str, float]] = Field(
        None,
        example={"0": 0.0},
        description="Value of each payment")
    day: Optional[Day]
    daypay: Optional[DayPay]
 """

""" class PaymentPlanResponse(BaseModel):
    numbers: Optional[List[ListConcepts]] """


# Get disbursement filter
""" class Infotaxes(BaseModel):
    code: Optional[str] = Field(
        None,
        example="iva",
        description="Tax code")
    name: Optional[str] = Field(
        None,
        example="iva",
        description="Tax name")
    tax: Optional[int] = Field(
        None,
        example="",
        description="Tax percentage")
    base: Optional[int] = Field(
        None,
        example="",
        description="Basis for obtaining the tax value")
    val: Optional[int] = Field(
        None,
        example="",
        description="Total value of the tax") """


""" class InfoChargesDetail(BaseModel):
    code: str = Field(
        None,
        example="administracion",
        description="Code of the charge to apply")
    name: str = Field(
        None,
        example="administracion",
        description="Name of the charge to apply")
    quantity: int = Field(
        None,
        example=1,
        description="Amount of charge to apply")
    unity_price: int = Field(
        None,
        example=0,
        description="Unit price per charge")
    base: int = Field(
        None,
        example=0,
        description="Basis for the collection of the charge")
    discount: int = Field(
        None,
        example=0,
        description="Discount value")
    neto: int = Field(
        None,
        example=0,
        description="Neto per unit of charge with discount")
    total_taxes: int = Field(
        None,
        example=0,
        description="Total per charge")
    total: int = Field(
        None,
        example=0,
        description="Total amount to pay for charges")
    taxes: Optional[List[Infotaxes]] """


""" class DisbursementFilterPaymentOndb(BaseModel):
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
        description="Payment method") """


""" class GeneralInformationRedeableCharges(BaseModel):
    value: float = Field(
        None,
        example=0.0,
        description="Charge for the charge"
    )
    taxes: float = Field(
        None,
        example=0.0,
        description="Tax for the charge"
    )
    total: float = Field(
        None,
        example=0.0,
        description="Total to pay per charge"
    ) """


""" class RedeableCharges(BaseModel):
    mora: GeneralInformationRedeableCharges
    seguro: GeneralInformationRedeableCharges
    interes: GeneralInformationRedeableCharges
    admonitracion: GeneralInformationRedeableCharges
    tecnologia: GeneralInformationRedeableCharges """


""" class ListMeta(BaseModel):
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
    meta: Optional[ListMeta] """


class ListPaymentes(BaseModel):
    id: int = Field(
        None,
        example=27391,
        description="Payment identifier")
    disbursement: str = Field(
        None,
        example="60f9da1799c76f89b687bc86",
        description=message_handler('DISBURSEMENT_IDENTIFIER'))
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
    charges_detail: Optional[List[InfoChargesDetail]]
    balance: int = Field(
        None,
        example=6261.9,
        description="Balance")
    paymentGateway: str = Field(
        None,
        example="PayU PSE Credicorp",
        description="Payment method")


# Disbursement amount to pay
class DisbursementAmountStillOwed(BaseModel):
    chargesDetails: InfoChargesDetail


class DisbursementAmountToPayCreditEnum(BaseModel):
    num: ListConcepts


class DisbursementAmountToPayCredit(BaseModel):
    credit: ListConcepts
    to_pay: DayPay
    still_owed: DisbursementAmountStillOwed


class DisbursementAmountToPay(BaseModel):
    disbursement: Optional[GeneralInfoDisbursement]
    result: Optional[DisbursementAmountToPayCredit]


class CreditLinesRequestGeneralResponseSerializer(BaseModel):
    email: str = Field(
        None,
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))

    amount: float = Field(
        None,
        example=200.000,
        description=message_handler('AMOUNT_REQUEST'))
    type_request: CreditLinesRequestsType = Field(
        None,
        example="increase",
        description=message_handler('TYPE_REQUEST'))
    credit_line_uid: str = Field(
        None,
        example="2021-07-22",
        description="credit line uid")
    status: str = Field(
        None,
        example="rejected",
        description="status")
    uid: str = Field(
        None,
        example="111313",
        description="Request uid")
    credit_current_amount: str = Field(
        None,
        example="111313",
        description="Credit line current value allowed")
    created_at: str = Field(
        None,
        example="22-07-2021"
    )

# DATA VALIDATOR TO SEND-------------------------------------------------------


""" class CreateDisbursementSerializer(BaseModel):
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
        description="Concept by which the disbursement is created") """


""" class UpdateCalculatorDisbursementSerializer(BaseModel):
    constants: InfoConstants """


""" class UpdateContactDisbursementSerializer(BaseModel):
    forms: ContactForms """


class PaymentPlanSerializer(BaseModel):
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


class CreateCreditLineSerializer(BaseModel):
    amount: int = Field(
        ...,
        example=1000000,
        description="Amount to apply for credit")
    max_quotas_allowed: int = Field(
        ...,
        example=2,
        description="Maximum number of installments to be requested"
        "from the line of credit",
        ge=1)
    credit_request_id: Optional[str] = Field(
        ...,
        example="529943761",
        description="identification number of the credit line configuration")


class CreateCreditLineBusSerializer(BaseModel):
    Message: Dict = Field(
        None,
        example={
            "contact": {
                "document": {
                    "number": "12345678"
                }
            },
            "approve_amount": 500000,
            "product": "11c6f66d-1427-4edb-b817-a9598989f2c1",
            "installments": 3,
            "credit_request_id": "3251214984"

        },
        description="Message body template")


class UpdateCreditLineSerializer(BaseModel):
    payment_day: Optional[int] = Field(
        None,
        example=28,
        description="Payday",
        ge=1)
    max_quotas_allowed: Optional[int] = Field(
        None,
        example=4,
        description="Maximum number of installments to be"
        "requested from the line of credit",
        ge=1)
    is_active: Optional[bool] = Field(
        None,
        example=True,
        description="Credit line status")
    amount_allowed: Optional[int] = Field(
        None,
        example=1000000,
        description="Amount allowed to lend from the credit line")
    base: Optional[int] = Field(
        None,
        example=200000,
        description="Value requested in the first time")


class ApplicationTransitionSerializer(BaseModel):
    startDate: Optional[str] = Field(
        None,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))


class DisbursementAmountToPaySerializer(BaseModel):
    startDate: date = Field(
        None,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))


class DisbursementBankInfoSerializer(BaseModel):
    destination_account_owner_name: Optional[str] = Field(
        None,
        example="Camilo",
        description="Destination account owner name")
    destination_bank_key: Optional[str] = Field(
        None,
        example="33",
        description="Destination bank key")
    destination_bank_name: Optional[str] = Field(
        None,
        example="Bancolombia",
        description="Destination bank name")
    destination_account_type: Optional[str] = Field(
        None,
        example="Ahorro",
        description="Destination account type")
    destination_account_num: Optional[str] = Field(
        None,
        example="123456",
        description="Destination account number")
    origin_bank_name: Optional[str] = Field(
        None,
        example="Bancolombia",
        description="Origin bank name")
    origin_account_type: Optional[str] = Field(
        None,
        example="Ahorros",
        description="Origin account type")
    origin_account_num: Optional[str] = Field(
        None,
        example="123429",
        description="Origin account number")


""" class TaxesPrepaidSeliazer(BaseModel):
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
    taxes: Optional[List[TaxesPrepaidSeliazer]] """


class FindOrCreateContactSerializer(BaseModel):
    document: str = Field(
        ...,
        example="1233459867",
        description="User document number")
    email: str = Field(
        ...,
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))
    name: Optional[str] = Field(
        ...,
        example="Santiago Gonzalez",
        description="Contact name")


class OtpSerializer(BaseModel):
    code_otp: str = Field(
        None,
        example="123123"
    )
    otp_info: str = Field(
        None,
        example="credit line ref"
    )
    ttl: str = Field(
        None,
        example=5,
        description="time in seconds"
    )


class PurchaseSerializer(BaseModel):
    code: str = Field(
        example="121323",
        description="code otp"
    )
    pos_transaction_id: str = Field(example="12123")
    store: str = Field(example="EDFE2L312")
    date: str = Field(example="2021-10-01 10:10:00")
    caja: str = Field(example="2")
    cajero: str = Field(example="23232")
    importe: str = Field(example="500000")
    products: List = Field(
        example=[
            {
                "quantity": "1",
                "unit_value": "100000",
                "total_value": "100000",
                "reference": "1",
                "product_name": "name"
            }
        ],
        description="Info to create products")


class ReverseSerializer(BaseModel):
    code: str = Field(
        ...,
        example="121323",
        description="code otp"
    )


class ItemReturnSerializer(BaseModel):
    purchase_id: str = Field(
        example="fa9def75-50cb-422b-b868-edf6b9f66476",
        description="Disbursment id"
    )
    reverse_reference: str = Field(
        example="fa9def75-50cb-422b-b868-edf6b9f66476",
        description="reference that identifies that return"
    )
    total_value: float = Field(
        example=22.2,
        description="Total amount to return")

    meta: Dict = Field(
        None,
        example={"products": [], "cajero": 1},
        description="Extra information")
# API RESPONSE--------------------------------------


class ApplicationTransitionResponseSerializer(BaseModel):
    id: str = Field(
        None,
        example="60f9ce0c0c22e95fc74da002",
        description="Application identifier")
    uid: str = Field(
        None,
        example="5a35ce00-84b0-4301-a4c8-7399460353bb",
        description=message_handler('UNIQUE_IDENTIFIER_APP'))


class ListMicrocreditoResponseSerializer(BaseModel):
    uid: str = Field(
        None,
        example=123456,
        description=message_handler('UNIQUE_IDENTIFIER_APP'))
    state: str = Field(
        None,
        example="init",
        description="Disbursement status")
    plan_start_date: str = Field(
        None,
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))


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
    data: InfoSavesuccessfullySave = "data saved successfully"


class DisbursementForgiveResponseSerializer(BaseModel):
    data: InfoForgive


class DisbursementPrepaidResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave


class CompaniesDisbursementsResponseSerializer(BaseModel):
    data: Optional[List[InfoDisbursementWithProductVersion]]
    pagination: Optional[InfoPagination]


class CompaniesDisbursementsByStateCompanyName(BaseModel):
    company_model: Optional[ListMicrocreditoResponseSerializer]


class CompaniesDisbursementsByStateResponseSerializer(BaseModel):
    data: Optional[CompaniesDisbursementsByStateCompanyName]
    pagination: InfoPaginationDisbursement


""" class CalculatorDisbursementResponseSerializer(BaseModel):
    constants: InfoConstants """


""" class CreateDisbursementResponseSerializer(BaseModel):
    uuid_disbursement: Optional[GeneralInfoDisbursement] """


""" class GetAllDisbursementResponseSerializer(BaseModel):
    disbursement: Optional[GeneralInfoAllDisbursement]
    pagination: InfoPaginationDisbursement """


class FormsResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave


class CreateCreditLineResponseSerializer(BaseModel):
    uid: str = Field(
        None,
        example="60f9c720659df73d1738ae62",
        description=message_handler('UNIQUE_IDENTIFIER_APP'))
    
class CreateCreditLineResponseErrorSerializer(BaseModel):
    date: str = Field(
        None,
        example="2021-10-10 10:10:10",
        description="Error generation server date"
    )
    status_code: str = Field(
        None,
        example="500",
        description="HTTP response status code"
    )
    message: str = Field(
        None,
        example="error sent to error logs"
    )
    error: str = Field(
        None,
        example="Error message"
    )
    



class GetProducTransitionsResponseSerializer(BaseModel):
    request_init: Optional[dict] = Field(
        None,
        example=[
            "request-ready-to-disburse",
            "request-rejected"
        ],
        description="Product transitions actions")

    request_ready_to_disburse: Optional[dict] = Field(
        None,
        example=[
            "request-disbursed",
            "request-rejected"
        ],
        description="Product transitions actions")

    request_disbursed: Optional[dict] = Field(
        None,
        example=[
            "request-paid"
        ],
        description="Product transitions actions")


class GetCreditLineResponseSerializer(BaseModel):
    uuid_product: Optional[SlugCreditLine]


class PaymentPlanResponseSerializer(BaseModel):
    data: Optional[PaymentPlanResponse]


class FindOrCreateContactSerializerResponseSerializer(BaseModel):
    data: SlugCreditLine


class DisbursementIsActiveIsOpen(BaseModel):
    uuid: Optional[GeneralInfoDisbursement]


""" class DisbursementIsActiveResponseSerializer(BaseModel):
    active_disbursements: Optional[DisbursementIsActiveIsOpen] """


""" class DisbursementIsOpenResponseSerializer(BaseModel):
    open_disbursements: Optional[DisbursementIsActiveIsOpen] """


""" class GetDisbursementFilters(BaseModel):
    disbursement: Optional[GeneralInfoDisbursement]
    paymentOndb: Optional[List[DisbursementFilterPaymentOndb]]
    extra_charges: Optional[List[PrepaidSerializer]]
    paymentPlan: Optional[PaymentPlanResponse]
    paymentsDone: Optional[PaymentPlanResponse]
    todayToPay: Optional[DayPay]
    chargesBeingCharged: Optional[ListConcepts] """


""" class GetDisbursementFiltersResponseSerializer(BaseModel):
    disbursements: Optional[List[Optional[GetDisbursementFilters]]]
    resume: Optional[DisbursementFilterResume]
    pagination: Optional[InfoPaginationDisbursement] """


class DisbursementAmountToPayResponseSerializer(BaseModel):
    data: DisbursementAmountToPay


class FindOrCreateContactResponseSerializer(BaseModel):
    data: Dict[str, str] = Field(
        None,
        example={"id": "4665fcc5-e492-493e-9be1-9d8566e4c2c4"},
        description="Unique identifier of the contact")


class DisbursementProofResponseSerializer(BaseModel):
    path: Optional[str]


class OtpResponseSerializer(BaseModel):
    message: str = Field(
        None,
        example="code otp will be validated"
    )
    status_code: str = Field(
        None,
        example="2000"
    )


class PurchaseResponseSerializer(BaseModel):
    customer_name: str = Field(
        None,
        example="User name")
    credit_line: str = Field(
        None,
        example="1212221213")
    purchase_id: str = Field(
        None,
        example="532221213",
        description="Disbursment id"
    )
    balance: str = Field(
        None,
        example="500000",
        description="remained credit"
    )
    status: str = Field(
        None,
        example="approved"
    )
    status_code: str = Field(
        None,
        example="01"
    )
    created_at: str = Field(
        None,
        example="22-07-2021"
    )


class ReverseResponseSerializer(BaseModel):
    customer_name: str = Field(
        None,
        example='Santiago',
        description="Remained credit"
    )
    credit_line: str = Field(
        None,
        example='44ac94de-36c4-4cb9-a8b0-3e6696eeaeb3',
        description="Credit line uuid identifier"
    )
    purchase_id: str = Field(
        None,
        example='8745d216-0e7c-472e-8828-2894b4b7b0fc',
        description=message_handler('DISBURSEMENT_UUID')
    )
    balance: float = Field(
        None,
        example=0.0,
        description=message_handler('AMOUNT_NOT_PAID')
    )
    status: str = Field(
        None,
        example='aproved',
        description=message_handler('STATE_PROCESS')
    )
    status_code: str = Field(
        None,
        example='01',
        description=message_handler('STATE_CODE')
    )
    created_at: str = Field(
        None,
        example=message_handler('TEST_DATE'),
        description="Date of completion of the process"
    )


class ItemReturnResponseSerializer(BaseModel):
    credit_line: str = Field(
        None,
        example="101913074957"
    )
    purchase_id: str = Field(
        None,
        example='8745d216-0e7c-472e-8828-2894b4b7b0fc',
        description=message_handler('DISBURSEMENT_UUID')
    )
    balance: float = Field(
        None,
        example=0.0,
        description=message_handler('AMOUNT_NOT_PAID')
    )
    status: str = Field(
        None,
        example='aproved',
        description=message_handler('STATE_PROCESS')
    )
    status_code: str = Field(
        None,
        example='01',
        description=message_handler('STATE_CODE')
    )
    created_at: str = Field(
        None,
        example=message_handler('TEST_DATE'),
        description="Date of completion of the process"
    )


class CreditInfoResponseSerializer(BaseModel):
    credit_line: str = Field(
        None,
        example="101913074957"
    )
    customer_name: str = Field(
        None,
        example='Customer name'
    )
    balance: float = Field(
        None,
        example=0.0,
        description=message_handler('AMOUNT_NOT_PAID')
    )
    status: str = Field(
        None,
        example='aproved',
        description=message_handler('STATE_PROCESS')
    )
    status_code: str = Field(
        None,
        example='01',
        description=message_handler('STATE_CODE')
    )
    created_at: str = Field(
        None,
        example=message_handler('TEST_DATE'),
        description="Creation date of the credit line"
    )


class CreditLinesResponse(BaseModel):
    contact: str = Field(
        None,
        example='121313212'
    )
    credit_type: str = Field(
        None,
        example='ordinario',
        description="ordinario or rotativo"
    )

    uid: str = Field(
        None,
        example="Credit line uid"
    )

    payments: int = Field(
        None,
        example=0,
        description="Number of payment"
    )

    payments_late: int = Field(
        None,
        example=2,
        description="Number of quotas late"
    )

    is_active: bool = Field(
        None,
        example=True,
        description="credit line status"
    )
    is_blocked: bool = Field(
        None,
        example=False,
        description="credit line status"
    )
    created_at: str = Field(
        None,
        example=message_handler('TEST_DATE'),
        description="Creation date of the credit line"
    )

    latest_update_amount: str = Field(
        None,
        example=message_handler('TEST_DATE'),
        description="latest_increase"
    )


class PaymentMethods(BaseModel):
    uuid: str = Field(
        ...,
        example="cf5c0101-ae05-4bee-8b92-c5f549bc1575",
        description="Payment method identifier"
    )
    name: list = Field(
        ...,
        example="Bancolombia - En linea",
        description="Payment method name"
    )


class PaymentMethodsResponseSerializer(BaseModel):
    payment_methods: Optional[List[PaymentMethods]]


class CreatePaymentSerializer(BaseModel):
    date: str = Field(
        example="2021-10-10 10:10:10",
        description="Creation date of payment"
    )
    amount: str = Field(
        example='230001'
    )
    reference: str = Field(
        example="3CD4L3DME",
        description="Unique id that identifies the payment"
    )
    provider_id: str = Field(
        example='223323213',
        description="Unique ID to identify which provider sends the payment"
    )
    credit_reference: str = Field(
        example='223323213',
        description="Credit line uid"
    )


class PaymentReverseSerializer(BaseModel):
    status: str = Field(
        None,
        example="reversed payment",
        description="Transaction status"
    )
    status_code: str = Field(
        None,
        example="2000",
        description="Transaction code"
    )
    created_at: str = Field(
        None,
        example="2021-12-02 10:10:02",
        description="Date the request was made"
    )


class TransactionsResponseSerializer(BaseModel):
    data: Optional[dict] = Field(
        None,
        example={
            "transactions": {
                "AAAA-MM-DD": [
                    {
                        "uuid": "transaccion number",
                        "date": "date of transactaction",
                        "capital": "amount",
                        "origin_payment": "description of payment",
                        "disbursement_id": "disbursement number",
                        "type": "payment - (type of transaction)",
                        "quotas": "installments covered with that payment",
                        "fng": 0,
                        "seg": 0,
                        "ea_iva": 0,
                        "payment_capital": "payment to capital",
                        "payment_charges": "payment to charges"
                    },
                    {
                        "uid": "disbursement number",
                        "principal": "disbursement amount",
                        "periods": "disbursement installments",
                        "date": "disbursement start_date",
                        "type": "disbursement - (type of transaction)",
                        "destination_account": "destination account"
                    }
                ]
            },
            "records": "total of records",
            "total_pages": "total of pages",
            "per_page": "items per page",
            "page": "actual page"
        }
    )


class CreditLinesRequestSerializer(BaseModel):
    email: str = Field(
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))

    amount: float = Field(
        example=200.000,
        description=message_handler('AMOUNT_REQUEST'))

    type_request: CreditLinesRequestsType = Field(
        example="increase",
        description=message_handler('TYPE_REQUEST'))

    credit_line_uid: str = Field(
        example="2021-07-22",
        description=message_handler('DISBURSEMENT_START_DATE'))


class CreditLinesRequestUpdateSerializer(BaseModel):
    amount: float = Field(
        example=200.000,
        description=message_handler('AMOUNT_REQUEST'))

    type_request: CreditLinesRequestsType = Field(
        example="increase",
        description=message_handler('TYPE_REQUEST'))

    email: str = Field(
        example="test@gmail.com",
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))


class CreditLinesRequestUpdateApplySerializer(BaseModel):
    status: CreditLinesRequestsStatus = Field(
        example="accepted",
        description="status")
    email: str = Field(
        example="test@gmail.com",
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))


class CreditLinesInfoResponseSerializer(BaseModel):
    data: Optional[List[CreditLinesResponse]]
    pagination: Optional[InfoPagination]


class CreditLinesReqResponseSerializer(BaseModel):
    data: Optional[List[CreditLinesRequestGeneralResponseSerializer]]
    pagination: Optional[InfoPagination]
