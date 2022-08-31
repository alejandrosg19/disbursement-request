from pydantic import BaseModel, Field
from typing import Dict, Optional

from app.api.v1.messages_handler import message_handler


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


class FindOrCreateContactResponseSerializer(BaseModel):
    data: Dict[str, str] = Field(
        None,
        example={"id": "4665fcc5-e492-493e-9be1-9d8566e4c2c4"},
        description="Unique identifier of the contact")
