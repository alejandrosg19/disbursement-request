from enum import Enum
from typing import Dict, Optional, List
from pydantic import BaseModel, Field

from app.api.v1.messages_handler import message_handler
from app.api.v1.serializers.pagination import InfoPagination


class CreditLinesRequestsType(str, Enum):
    INCREASE = "increase"
    DECREASE = "decrease"


class CreditLinesRequestsStatus(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"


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


class CreateCreditLineResponseSerializer(BaseModel):
    uid: str = Field(
        None,
        example="60f9c720659df73d1738ae62",
        description=message_handler('UNIQUE_IDENTIFIER_APP'))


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


class GetCreditLineResponseSerializer(BaseModel):
    uuid_product: Optional[SlugCreditLine]


class ItemsGetLineFilters(BaseModel):
    product: Optional[str] = Field(
        None,
        example="2647b760-3fa0-4768-a96b-ce8c46a52d8c",
        description="Filter to search product")
    credit_line: Optional[str] = Field(
        None,
        example="101449965439",
        description="Filter to find credit line by uid")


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


class CreditLinesInfoResponseSerializer(BaseModel):
    data: Optional[List[CreditLinesResponse]]
    pagination: Optional[InfoPagination]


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


class CreditLinesRequestUpdateSerializer(BaseModel):
    amount: float = Field(
        example=200.000,
        description=message_handler('AMOUNT_REQUEST'))

    type_request: CreditLinesRequestsType = Field(
        example="increase",
        description=message_handler('TYPE_REQUEST'))

    email: str = Field(
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))


class CreditLinesReqResponseSerializer(BaseModel):
    data: Optional[List[CreditLinesRequestGeneralResponseSerializer]]
    pagination: Optional[InfoPagination]


class CreditLinesRequestUpdateApplySerializer(BaseModel):
    status: CreditLinesRequestsStatus = Field(
        example="accepted",
        description="status")
    email: str = Field(
        example=message_handler('TEST_MAIL'),
        description=message_handler('CONTACT_EMAIL'),
        regex=message_handler('REGEX'))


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


class ItemsGetCreditLinesRequestFilters(BaseModel):
    uid: Optional[str] = Field(
        None,
        example="11122291",
        description="uid request")
    email: Optional[str] = Field(
        None,
        example=message_handler('TEST_MAIL'),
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
