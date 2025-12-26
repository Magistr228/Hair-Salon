from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional


class AppointmentBase(BaseModel):
    client_name: str = Field(..., min_length=1, max_length=100)
    service: str = Field(..., min_length=1, max_length=100)
    appointment_date: date
    appointment_time: str = Field(..., pattern="^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$")
    phone: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(AppointmentBase):
    pass


class AppointmentReschedule(BaseModel):
    new_date: date


class AppointmentResponse(AppointmentBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True