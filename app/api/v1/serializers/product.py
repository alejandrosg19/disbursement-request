from pydantic import BaseModel, Field
from typing import Optional

from app.api.v1.messages_handler import message_handler


class GetProducTransitionsResponseSerializer(BaseModel):
    request_init: Optional[dict] = Field(
        None,
        example=[
            "request-ready-to-disburse",
            "request-rejected"
        ],
        description=message_handler('PRODUCT_TRANSITIONS'))

    request_ready_to_disburse: Optional[dict] = Field(
        None,
        example=[
            "request-disbursed",
            "request-rejected"
        ],
        description=message_handler('PRODUCT_TRANSITIONS'))

    request_disbursed: Optional[dict] = Field(
        None,
        example=[
            "request-paid"
        ],
        description=message_handler('PRODUCT_TRANSITIONS'))
