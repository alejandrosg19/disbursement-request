from pydantic import BaseModel, Field
from typing import Optional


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
