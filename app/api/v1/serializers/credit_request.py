from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from app.api.v1.messages_handler import message_handler
from app.api.v1.serializers.pagination import InfoPagination
from app.api.v1.serializers.serializer_field_handler import field_handler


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


# RESPONSE
class Constants(BaseModel):
    fng_iva_constant: Optional[float]
    seguro_constant: Optional[float]
    administracion_constant: Optional[float]
    dias_gracia_interes: Optional[int]
    periodos_constant: Optional[int]
    fng_value: Optional[float]
    dias_gracia_capital: Optional[int]
    capital_constant: Optional[float]
    tecnologia_constant: Optional[float]
    fng_type: Optional[str]
    iva_constant: Optional[float]
    decimal_presition_constant: Optional[int]
    interes_constant: Optional[float]
    period_length_constant: Optional[int]


class CalculatorValues(BaseModel):
    period: Optional[Dict[str, str]]
    constants: Optional[Constants]
    output: Optional[dict]
    user: Optional[dict]
    product: Optional[dict]
    applications: Optional[List[dict]]
    specificDate: Optional[str]
    exceptionDate: Optional[str]
    monthly_fng_date: Optional[str]


class CalculatorConfig(BaseModel):
    calculator_values: Optional[CalculatorValues]
    calculation_steps: Optional[List[str]]
    charges_configuration: Optional[dict]
    charges_prepaid: Optional[list]
    taxes_types: Optional[list]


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


class CreditRequestResponde(BaseModel):
    credit_request: Optional[List[Optional[CreditRequest]]]
    paginator: Optional[InfoPagination]
