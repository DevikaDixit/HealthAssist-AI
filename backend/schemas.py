
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


# ==============================
# PATIENT SCHEMAS
# ==============================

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


# ==============================
# DOCTOR SCHEMAS
# ==============================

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


# ==============================
# APPOINTMENT SCHEMAS
# ==============================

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
    query: str | None = None
    status: str | None = None
    resolution_note: str | None = None


class StaffRequestResponse(BaseModel):
    id: int
    patient_id: int | None
    query: str
    department: str
    status: str
    resolution_note: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================
# HEALTHCARE SERVICE SCHEMAS
# ==============================

class HealthcareServiceCreate(BaseModel):
    name: str
    department: str
    description: str
    available: bool = True


class HealthcareServiceUpdate(BaseModel):
    name: str
    department: str
    description: str
    available: bool = True


class HealthcareServiceResponse(BaseModel):
    id: int
    name: str
    department: str
    description: str
    available: bool

    model_config = ConfigDict(from_attributes=True)
