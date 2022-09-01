from datetime import date
from typing import Dict, Optional, List
from pydantic import BaseModel, Field

from app.api.v1.messages_handler import message_handler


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
        description="Amount to pay for arrears")


class ListConcepts(BaseModel):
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
        description="Value of each payment"
    )
    day: Optional[Day]
    daypay: Optional[DayPay]


class PaymentPlanResponse(BaseModel):
    numbers: Optional[List[ListConcepts]]


class GeneralInformationRedeableCharges(BaseModel):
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
    )


class RedeableCharges(BaseModel):
    mora: GeneralInformationRedeableCharges
    seguro: GeneralInformationRedeableCharges
    interes: GeneralInformationRedeableCharges
    admonitracion: GeneralInformationRedeableCharges
    tecnologia: GeneralInformationRedeableCharges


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


class PaymentPlanResponseSerializer(BaseModel):
    data: Optional[PaymentPlanResponse]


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


class ReverseSerializer(BaseModel):
    code: str = Field(
        ...,
        example="121323",
        description="code otp"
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


class OtpResponseSerializer(BaseModel):
    message: str = Field(
        None,
        example="code otp will be validated"
    )
    status_code: str = Field(
        None,
        example="2000"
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
