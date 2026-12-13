
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class PatientCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str | None = None


class PatientUpdate(BaseModel):
    name: str
    email: EmailStr
    phone: str | None = None


class PatientResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: str | None = None

    model_config = ConfigDict(from_attributes=True)


class DoctorCreate(BaseModel):
    name: str
    specialization: str


class DoctorUpdate(BaseModel):
    name: str
    specialization: str
    available: bool = True


class DoctorResponse(BaseModel):
    id: int
    name: str
    specialization: str | None
    available: bool

    model_config = ConfigDict(from_attributes=True)


class AppointmentCreate(BaseModel):
    patient_id: int
    doctor_id: int
    appointment_date: datetime


class AppointmentUpdate(BaseModel):
    patient_id: int
    doctor_id: int
    appointment_date: datetime
    status: str = "pending"


class AppointmentResponse(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    appointment_date: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)


# ==============================
# STAFF REQUEST SCHEMAS
# ==============================

class StaffRequestCreate(BaseModel):
    patient_id: int | None = None
    query: str


class StaffRequestUpdate(BaseModel):
    patient_id: int | None = None
    query: str
    status: str


class StaffRequestResponse(BaseModel):
    id: int
    patient_id: int | None
    query: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)