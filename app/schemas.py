from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List


class OperatorBase(BaseModel):
    name: str
    email: EmailStr
    is_active: bool = True
    max_load: int = Field(default=10, ge=1)


class OperatorCreate(OperatorBase):
    pass


class OperatorUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    max_load: Optional[int] = Field(None, ge=1)


class Operator(OperatorBase):
    id: int
    created_at: datetime
    current_load: Optional[int] = 0

    class Config:
        from_attributes = True


class LeadBase(BaseModel):
    external_id: str
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    name: Optional[str] = None


class LeadCreate(LeadBase):
    pass


class Lead(LeadBase):
    id: int
    created_at: datetime
    contact_count: Optional[int] = 0

    class Config:
        from_attributes = True


class SourceBase(BaseModel):
    name: str
    bot_id: str
    description: Optional[str] = None


class SourceCreate(SourceBase):
    pass


class Source(SourceBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class OperatorSourceWeightBase(BaseModel):
    operator_id: int
    source_id: int
    weight: int = Field(default=1, ge=1)


class OperatorSourceWeightCreate(OperatorSourceWeightBase):
    pass


class OperatorSourceWeight(OperatorSourceWeightBase):
    id: int

    class Config:
        from_attributes = True


class ContactBase(BaseModel):
    lead_external_id: str
    source_bot_id: str
    message: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    name: Optional[str] = None


class ContactCreate(ContactBase):
    pass


class Contact(ContactBase):
    id: int
    lead_id: int
    source_id: int
    operator_id: Optional[int]
    status: str
    created_at: datetime
    assigned_at: Optional[datetime]

    class Config:
        from_attributes = True


class ContactWithDetails(Contact):
    lead: Lead
    source: Source
    operator: Optional[Operator]


class DistributionStats(BaseModel):
    source_id: int
    source_name: str
    operator_id: int
    operator_name: str
    contact_count: int
    weight: int