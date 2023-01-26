from datetime import date
from typing import Any, Optional, List
from pydantic import BaseModel, Field
from app.api.v1.messages_handler import message_handler
from app.api.v1.serializers.credit_line import CreditLinesResponse
from app.api.v1.serializers.payments import (
    CalculatorConfig,
    DayPay,
    InfoChargesDetail,
    InfoConstants,
    InfoQuotas,
    InfoSavesuccessfullySave,
    ListConcepts,
    ListPayments,
    PaymentPlanResponse,
    RedeableCharges
)
from app.api.v1.serializers.contact import ContactForms, GeneralContactBank
from app.api.v1.serializers.pagination import InfoPagination
from app.api.v1.serializers.serializer_field_handler import field_handler


class GeneralInfoDisbursement(BaseModel):
    uid: str = field_handler('DISBURSEMENT_UID')
    uuid: str = field_handler('DISBURSEMENT_UUID')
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
    plan_start_date: str = field_handler('START_DATE')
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
    periods: int = field_handler('PERIODS')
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
    startDate: date = field_handler('START_DATE', req=...)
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
    perPage: Optional[int] = field_handler('PER_PAGE')
    pageNumber: Optional[int] = field_handler('PAGE_NUMBER')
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
    idDisbursement: Optional[str] = Field(
        None,
        example="637cd9a4cbe2716e60f2dc38",
        description=(
            "This parameter is used to find the id of the disbursement quickly, "
            "and only returns that disbursement if found, it receives both the ObjectId and the uid."))


class GeneralContact(BaseModel):
    updated_at: Optional[date] = Field(
        None,
        example="2022-02-15",
        description="Contact update date")
    created_at: Optional[date] = Field(
        None,
        example="2021-01-15",
        description="Contact creation date")
    document: str = field_handler('CONTACT_DOCUMENT')
    uuid: str = field_handler('DISBURSEMENT_UUID')
    email: str = field_handler('EMAIL')
    name: str = field_handler('CONTACT_NAME')


class GeneralInfoAllDisbursement(BaseModel):
    plan_start_date: str = field_handler('START_DATE')
    principal: int = field_handler('PRINCIPAL')
    periods: int = field_handler('PERIODS')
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
    perPage: Optional[int] = field_handler('PER_PAGE')
    pageNumber: Optional[int] = field_handler('PAGE_NUMBER')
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


class ApplicationTransitionSerializer(BaseModel):
    startDate: Optional[str] = field_handler('START_DATE')


class ApplicationTransitionResponseSerializer(BaseModel):
    id: str = Field(
        None,
        example="60f9ce0c0c22e95fc74da002",
        description="Application identifier")
    uid: str = Field(
        None,
        example="5a35ce00-84b0-4301-a4c8-7399460353bb",
        description=message_handler('UNIQUE_IDENTIFIER_APP'))


class DisbursementPaymentList(BaseModel):
    payments: Optional[List[ListPayments]]
    pagination: InfoPagination


class DisbursementPaymentResponseSerializer(BaseModel):
    data: DisbursementPaymentList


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


class GeneralInfoResponseSerializer(BaseModel):
    data: Optional[dict] = Field(
        None,
        example={
            "101000000485": {
                "updated_at": "2023-01-23 15:27:28",
                "created_at": "2023-01-23 15:27:28",
                "uuid": "64213461-9365-44e8-899c-f4d86be8292a",
                "uid": "101000000485",
                "contact_id": "6380cd51ded6abfae923d471",
                "product_id": "1a625c74-fb65-4f87-a8f8-d09852543ebc",
                "is_active": True,
                "is_blocked": False,
                "state": "allowed",
                "payment_day": 1,
                "base": 1000000.0,
                "amount_allowed": 1000000.0,
                "amount_enabled": 500000.0,
                "balance": 500000.0,
                "max_quotas_allowed": 1,
                "credit_request_id": "1111111111",
                "id": "63ceedb05b643c2a01e5f9be",
                "disbursements": [
                    {
                        "updated_at": "2023-01-23 15:29:14",
                        "created_at": "2023-01-23 15:27:33",
                        "uid": "790545337",
                        "uuid": "40c34e39-0101-43fd-9b37-857cb2cb5f08",
                        "contact_id": "6380cd51ded6abfae923d471",
                        "product_id": "1a625c74-fb65-4f87-a8f8-d09852543ebc",
                        "credit_line_id": "63ceedb05b643c2a01e5f9be",
                        "policies": "we need that products api give us this key",
                        "flow_state": "request-disbursed",
                        "flow_state_reason": "",
                        "request_date": "2022-03-25 00:00:00",
                        "plan_start_date": "2023-01-23 00:00:00",
                        "plan_finish_date": "2023-02-22 00:00:00",
                        "quotas": [
                            {
                                "uuid": "73080b94-b63f-4cc9-8c6e-1bf2867bdafa",
                                "quota_number": 1,
                                "charges": {
                                    "capital": 500000.0,
                                    "interes": 9384.63,
                                    "administracion": 0,
                                    "administracion_iva": 0.0,
                                    "tecnologia": 0,
                                    "tecnologia_iva": 0.0,
                                    "seguro": 75.0,
                                    "fng": 1950.0,
                                    "fng_iva": 370.5,
                                    "iva": 370.5,
                                    "cuota": 511780.13,
                                    "disponible": 500000.0
                                },
                                "start_date": "2023-01-23",
                                "payment_date": "2023-02-22",
                                "is_late": None,
                                "late_till": None,
                                "deleted_at": None
                            }
                        ],
                        "calculator_config": {
                            "constants": {
                                "fng_iva_constant": 0.19,
                                "seguro_constant": 0.015,
                                "administracion_constant": 0,
                                "dias_gracia_interes": 0,
                                "periodos_constant": 2,
                                "fng_value": 0.39,
                                "dias_gracia_capital": 0,
                                "capital_constant": 1000000000,
                                "tecnologia_constant": 0,
                                "fng_type": "mensual",
                                "iva_constant": 0.19,
                                "decimal_presition_constant": 2,
                                "interes_constant": 0.25,
                                "period_length_constant": 30
                            },
                            "period": {
                                "type": "month",
                                "holidays": ""
                            },
                            "output": {
                                "constants": True,
                                "formulas": True,
                                "filters": [
                                    "quota",
                                    "total"
                                ]
                            },
                            "product": {
                                "name": "aliatu-cuota-variable-estandar",
                                "id": "487ff50c-f49a-11eb-9a03-0242ac130003"
                            }
                        },
                        "contact_bank": {},
                        "contact_forms": {},
                        "concept": "Example concept",
                        "meta_info": {},
                        "principal": 500000.0,
                        "original_principal": 500000.0,
                        "periods": 1,
                        "period_type": "month",
                        "days_late": 0,
                        "is_active": True,
                        "payments_plan": [
                            {
                                "link": "payments_plan/2023/01/23/40c34e39-0101-43fd-9b37-857cb2cb5f08.pdf",
                                "date": "2023-01-23 15:29:14"
                            }
                        ],
                        "id": "63ceedb55b643c2a01e5f9c0",
                        "payments": []
                    }
                ]
            }
        }
    )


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


class DisbursementAmountToPaySerializer(BaseModel):
    startDate: date = field_handler('START_DATE')


class DisbursementAmountStillOwed(BaseModel):
    chargesDetails: InfoChargesDetail


class DisbursementAmountToPayCredit(BaseModel):
    credit: ListConcepts
    to_pay: DayPay
    still_owed: DisbursementAmountStillOwed


class DisbursementAmountToPay(BaseModel):
    disbursement: Optional[GeneralInfoDisbursement]
    result: Optional[DisbursementAmountToPayCredit]


class DisbursementAmountToPayResponseSerializer(BaseModel):
    data: DisbursementAmountToPay


class DisbursementPrepaidResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave


class InfoForgive(BaseModel):
    forgivenAmount: float = Field(
        None,
        example="10000",
        description="forgiven amount")


class DisbursementForgiveResponseSerializer(BaseModel):
    data: InfoForgive


class InfoDisbursementWithProductVersion(BaseModel):
    uid: str = field_handler('DISBURSEMENT_UID')
    uuid: str = field_handler('DISBURSEMENT_UUID')
    created_at: str = Field(
        None,
        example="2021-10-10",
        description="Disbursement creation date")
    contact_document: str = field_handler('CONTACT_DOCUMENT')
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
    periods: int = field_handler('PERIODS')
    principal: int = field_handler('PRINCIPAL')
    plan_start_date: str = field_handler('START_DATE')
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


class CompaniesDisbursementsResponseSerializer(BaseModel):
    data: Optional[List[InfoDisbursementWithProductVersion]]
    pagination: Optional[InfoPagination]


class ItemsGetDisbursementCompanyFilters(BaseModel):
    perPage: Optional[int] = field_handler('PER_PAGE')
    pageNumber: Optional[int] = field_handler('PAGE_NUMBER')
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


class ListMicrocreditoResponseSerializer(BaseModel):
    uid: str = Field(
        None,
        example=123456,
        description=message_handler('UNIQUE_IDENTIFIER_APP'))
    state: str = Field(
        None,
        example="init",
        description="Disbursement status")
    plan_start_date: str = field_handler('START_DATE')


class CompaniesDisbursementsByStateCompanyName(BaseModel):
    company_model: Optional[ListMicrocreditoResponseSerializer]


class CompaniesDisbursementsByStateResponseSerializer(BaseModel):
    data: Optional[CompaniesDisbursementsByStateCompanyName]
    pagination: InfoPaginationDisbursement


class ItemReturnSerializer(BaseModel):
    purchase_id: str = field_handler('DISBURSEMENT_UUID')
    reverse_reference: str = Field(
        example="fa9def75-50cb-422b-b868-edf6b9f66476",
        description="reference that identifies that return"
    )
    total_value: float = Field(
        example=22.2,
        description="Total amount to return")

    meta: dict = Field(
        None,
        example={"products": [], "cajero": 1},
        description="Extra information")


class ItemReturnResponseSerializer(BaseModel):
    credit_line: str = field_handler('CREDIT_LINE_UID')
    purchase_id: str = field_handler('DISBURSEMENT_UUID')
    balance: float = field_handler('BALANCE')
    status: str = field_handler('STATUS')
    status_code: str = Field(
        None,
        example='01',
        description=message_handler('STATE_CODE')
    )
    created_at: str = Field(
        None,
        example=message_handler('TEST_FULL_DATE'),
        description="Date of completion of the process"
    )


class GeneralInfoDisbursementResponseSerializer(BaseModel):
    disbursement: Optional[GeneralInfoDisbursement]


class DisbursementBankInfoResponseSerializer(BaseModel):
    data: InfoSavesuccessfullySave = "data saved successfully"


class GetAllInfoContact(BaseModel):
    credit_line_uuid: Optional[GeneralInfoDisbursement]
