
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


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


class AIChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000
    )

    session_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )



class AIConfirmBookingRequest(BaseModel):
    session_id: str
    action_id: int

class AIAppointmentActionRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    appointment_id: int = Field(gt=0)


class AIConfirmActionRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    action_id: int = Field(gt=0)

class AIIdentifyPatientRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    patient_id: int = Field(gt=0)
    email: EmailStr

# ==============================
# AUTHENTICATION SCHEMAS
# ==============================

class PatientRegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = None
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: EmailStr
    role: str
    patient_id: int | None = None


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    patient_id: int | None = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)