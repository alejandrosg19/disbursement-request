from pydantic import BaseModel


class CreateDisbursementSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class PaymentPlanSerializer(BaseModel):
    principalAmount: str
    numberOfPeriods: str
    startDate: str


class CreateCreditLineSerializer(BaseModel):
    amount: int
    max_quotas_allowed: int


class ApplicationTransitionSerializer(BaseModel):
    startDate: str


class DisbursementAmountToPaySerializer(BaseModel):
    startDate: str


class DisbursementBankInfoSerializer(BaseModel):
    bank_name: str
    account_type: str
    account_num: str


class PrepaidSerializer(BaseModel):
    scope: str
    name: str
    value: str
    description: str
    binded_to: str
    code: str
    meta_info: str
