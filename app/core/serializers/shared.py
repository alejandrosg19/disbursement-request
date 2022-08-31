from ast import Dict, List
from enum import Enum
from datetime import date
from pydantic import BaseModel, Field
from typing import Optional

from app.api.v1.messages_handler import message_handler
from app.core.serializers.payments_plan_info import *


# ENUMS---------------------------
class EnumDocumentType(str, Enum):
    cc = "CC"
    ti = "TI"
    ce = "CE"
    pa = "PA"
    nit = "NIT"

class GeneralContactBank(BaseModel):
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


class ContactFormsContact(BaseModel):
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
    
    
class InfoConstants(BaseModel):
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
        description="Value to pay of the constant periods")
    
class InfoSavesuccessfullySave(BaseModel):
    message: str = Field(
        None,
        example="data saved successfully",
        description="The information has been saved successfully")

class Infotaxes(BaseModel):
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
        description="Total value of the tax")
    
class InfoChargesDetail(BaseModel):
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
    taxes: Optional[List[Infotaxes]]
    