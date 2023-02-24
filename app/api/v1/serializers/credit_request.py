from datetime import date
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from app.api.v1.messages_handler import message_handler
from app.api.v1.serializers.pagination import InfoPagination
from app.api.v1.serializers.serializer_field_handler import field_handler
from app.api.v1.serializers.payments import CalculatorConfig, GeneralInfoConstants


# PARAMS
class ItemsGetCreditRequestFilters(BaseModel):
    code: Optional[str] = Field(
        None,
        example='123456',
        description=message_handler('CREDIT_REQUEST_CODE')
    )
    perPage: Optional[int] = field_handler('PER_PAGE')
    pageNumber: Optional[int] = field_handler('PAGE_NUMBER')
    orderBy: Optional[str] = Field(
        None,
        example="asc(ej: created_at) desc(ej: -created_at)",
        description="Organize information ascending or descending")


class ItemsGetUpdateRequestsFilters(BaseModel):
    uid: str = field_handler('UPDATE_CREDIT_REQUEST_UID')
    perPage: Optional[int] = field_handler('PER_PAGE')
    pageNumber: Optional[int] = field_handler('PAGE_NUMBER')
    orderBy: Optional[str] = Field(
        None,
        example="asc(ej: created_at) desc(ej: -created_at)",
        description="Organize information ascending or descending")


# BODY
class CreateUpdateRequestSerializer(BaseModel):
    constants: Optional[GeneralInfoConstants]


class AcceptDennyUpdateRequestSerializer(BaseModel):
    status: str = Field(
        None,
        example="accepted",
        description="accept or rejected update request")


# RESPONSE
class ProductConfig(BaseModel):
    automatic_transitions: Optional[list]
    calculator_config: Optional[CalculatorConfig]
    charges: Optional[dict]
    extra: Optional[Dict[str, str]]
    retention_service: Optional[Dict[str, str]]
    transitions: Optional[dict]


class CreditRequest(BaseModel):
    code: Optional[str]
    uuid_product: Optional[str]
    related_code: Optional[str]
    product_name: Optional[str]
    request_date: Optional[str]
    block: Optional[bool]
    process: Optional[str]
    steps: Optional[dict]
    product_config: Optional[ProductConfig]
    request_amount: Optional[dict]
    approve_amout: Optional[dict]
    status: List[Optional[dict]]
    current_state: Optional[dict]
    payments: Optional[dict]
    contact: Optional[dict]
    guarantor: Optional[dict]
    current_step: Optional[str]
    next_step: Optional[str]
    score: Optional[str]
    expiration_score: Optional[str]
    comppleted: Optional[bool]
    disbursement: Optional[dict]
    merchant_disursement: Optional[dict]
    internal_states: Optional[dict]
    request_limit: Optional[dict]
    form_process: Optional[dict]
    alliance: Optional[dict]
    rfc: Optional[str]


class GetCreditRequestResponde(BaseModel):
    credit_request: Optional[List[Optional[CreditRequest]]]
    paginator: Optional[InfoPagination]


class CreateUpdateRequestResponse(BaseModel):
    request_update: str = field_handler('UPDATE_CREDIT_REQUEST_UID')
    msg: str = field_handler('MESSAGE_SUCCESS')


class GetRequestUpdateResponde(BaseModel):
    updated_at: Optional[date] = Field(
        None,
        example="2022-02-15",
        description="Request update, update date")
    created_at: Optional[date] = Field(
        None,
        example="2021-01-15",
        description="Request update creation date")
    uid: str = field_handler('UPDATE_CREDIT_REQUEST_UID')
    code_credit_request: Optional[str] = Field(
        None,
        example='123456',
        description=message_handler('CREDIT_REQUEST_CODE'))
    status: str = Field(
        None,
        example="request-pending",
        description="State in which the request update is located")
    data_to_update: Optional[CreateUpdateRequestSerializer]
    previous_credit_request: Optional[CreditRequest]
    id: str = field_handler('UPDATE_REQUEST_ID_MONGO')


class AcceptDennyUpdateRequestResponse(BaseModel):
    uid: str = field_handler('UPDATE_CREDIT_REQUEST_UID')
    code_credit_request: Optional[str] = Field(
        None,
        example='123456',
        description=message_handler('CREDIT_REQUEST_CODE'))
    data_update: Optional[CreateUpdateRequestSerializer]
    msg: str = field_handler('MESSAGE_SUCCESS')
