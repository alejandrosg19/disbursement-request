from datetime import date
from enum import Enum
from pydantic import BaseModel, Field
from typing import Dict, Optional

from app.api.v1.messages_handler import message_handler
from app.api.v1.serializers.serializer_field_handler import field_handler


class EnumDocumentType(str, Enum):
    cc = "CC"
    ti = "TI"
    ce = "CE"
    pa = "PA"
    nit = "NIT"


class GeneralContactBank(BaseModel):
    destination_account_owner_name: Optional[str] = Field(
        None,
        example=message_handler('TEST_NAME'),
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


class ContactFormsContact(BaseModel):
    cedula: str = Field(
        None,
        example="1022399900",
        description=message_handler('CONTACT_IDENTIFIER_NUMBER'))
    first_name: str = field_handler('FIRST_NAME')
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
    email: str = field_handler('EMAIL')
    cellphone: int = Field(
        None,
        example=3138303314,
        description="Contact cell phone number")


class ContactFormsContactInfo(BaseModel):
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
        description="Informed by")


class ContactFormsContactWork(BaseModel):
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
        description="Economic sector in which it operates")


class ContactFormseExtra(BaseModel):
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
        description="Grace period")


class ContactForms(BaseModel):
    contact: Optional[ContactFormsContact]
    contact_info: Optional[ContactFormsContactInfo]
    contact_work: Optional[ContactFormsContactWork]
    extra: Optional[ContactFormseExtra]


class FindOrCreateContactSerializer(BaseModel):
    document: str = Field(
        ...,
        example="1233459867",
        description="User document number")
    email: str = field_handler('EMAIL_REGEX', req=...)
    name: Optional[str] = field_handler('CONTACT_NAME', req=...)


class FindOrCreateContactResponseSerializer(BaseModel):
    data: Dict[str, str] = Field(
        None,
        example={"id": "4665fcc5-e492-493e-9be1-9d8566e4c2c4"},
        description="Unique identifier of the contact")


class DeleteInfoContact(BaseModel):
    message: str = field_handler('SUCCESS', req=...)
    disbursements_uid: str = field_handler('GENERAL_UUID')
    credit_line_uid: str = field_handler('GENERAL_UUID')
    payment_requests_uid: str = field_handler('GENERAL_UUID')
    payments_uid: str = field_handler('GENERAL_UUID')


class DeleteInfoContactResponseSerializer(BaseModel):
    data: Optional[DeleteInfoContact]
