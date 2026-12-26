import os
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from schemas import (
    PatientCreate, PatientUpdate, PatientResponse,
    DoctorCreate, DoctorUpdate, DoctorResponse,
    AppointmentCreate, AppointmentResponse,
    StaffRequestCreate, StaffRequestUpdate, StaffRequestResponse,
    HealthcareServiceCreate, HealthcareServiceUpdate,
    HealthcareServiceResponse,
    AIChatRequest,
    AIConfirmBookingRequest,
    AIIdentifyPatientRequest,
    AIConfirmActionRequest,
    PatientRegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse
)

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    get_current_patient,
    require_admin
)

import models
from database import engine, get_db
import logging
import re

from pydantic import BaseModel, Field
class AppointmentStatusUpdate(BaseModel):
    status: str
from services.ai_service import (
    generate_ai_response,
    extract_booking_details
)
from services.agent_service import generate_agent_response
from services.rag_service import generate_rag_response

# Create database tables
models.Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="HealthAssist AI",
    description="Healthcare Appointment and Patient Assistance Platform",
    version="1.0.0"
)

corsorigin=[
    origin.strip()
    for origin in os.getenv("CORS_ORIGIN","").split(',')
    if origin.strip()
    ]

# React frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=corsorigin,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# AUTHENTICATION APIs
# ==========================================


@app.post(
    "/auth/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register_patient(
    request: PatientRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new patient and create their login account.

    Public registration always creates the patient role.
    Existing patient profiles cannot be claimed through
    public registration.
    """

    email = str(request.email).lower()

    # Check whether a login account already exists
    existing_user = db.query(models.User).filter(
        models.User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    # Do not allow public registration to claim an existing profile
    existing_patient = db.query(models.Patient).filter(
        models.Patient.email.ilike(email)
    ).first()

    if existing_patient:
        raise HTTPException(
            status_code=409,
            detail=(
                "A patient profile with this email already exists. "
                "Please contact the administrator to activate access."
            )
        )

    try:
        # Create patient profile
        patient = models.Patient(
            name=request.name,
            email=email,
            phone=request.phone
        )

        db.add(patient)
        db.flush()

        # Create login account linked to patient
        user = models.User(
            email=email,
            hashed_password=hash_password(request.password),
            role="patient",
            patient_id=patient.id,
            is_active=True
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        # Generate access token
        access_token = create_access_token(user)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "patient_id": user.patient_id
        }

    except Exception:
        db.rollback()
        raise


@app.post(
    "/auth/login",
    response_model=TokenResponse
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """Authenticate a patient or administrator."""

    email = str(request.email).lower()

    user = db.query(models.User).filter(
        models.User.email == email
    ).first()

    # Use a generic error to avoid revealing whether an email exists
    if not user or not verify_password(
        request.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive."
        )

    access_token = create_access_token(user)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email,
        "role": user.role,
        "patient_id": user.patient_id
    }


@app.get(
    "/auth/me",
    response_model=UserResponse
)
def get_my_account(
    current_user: models.User = Depends(get_current_user)
):
    """Return the currently authenticated account."""

    return current_user

logger = logging.getLogger(__name__)


# Appointment update request used by the API.
# patient_id is optional because patient accounts must derive it from JWT.
class AppointmentUpdateRequest(BaseModel):
    patient_id: int | None = None
    doctor_id: int
    appointment_date: datetime
    status: str | None = None


# =================================
# APPOINTMENT SCHEDULING SETTINGS
# =================================

HOSPITAL_TIMEZONE = ZoneInfo("Asia/Kolkata")

WORKING_START = time(9, 0)
WORKING_END = time(18, 0)

SLOT_DURATION_MINUTES = 30

ACTIVE_APPOINTMENT_STATUSES = ["pending", "confirmed"]


def normalize_appointment_datetime(appointment_date: datetime) -> datetime:
    """
    Convert timezone-aware appointment dates to Indian local time.
    Store appointment dates as timezone-naive Indian local time.
    """

    if appointment_date.tzinfo is not None:
        appointment_date = appointment_date.astimezone(
            HOSPITAL_TIMEZONE
        ).replace(tzinfo=None)

    return appointment_date


def validate_appointment_slot(appointment_date: datetime):
    """
    Validate working day, working hours,
    30-minute intervals and future appointment time.
    """

    appointment_date = normalize_appointment_datetime(
        appointment_date
    )

    # Monday = 0, Sunday = 6
    if appointment_date.weekday() == 6:
        raise HTTPException(
            status_code=400,
            detail="Appointments are not available on Sundays."
        )

    appointment_time = appointment_date.time()

    # Check working hours
    if not (WORKING_START <= appointment_time < WORKING_END):
        raise HTTPException(
            status_code=400,
            detail="Appointments are available only between 9 AM and 6 PM."
        )

    # Check 30-minute boundaries
    if (
        appointment_date.minute % SLOT_DURATION_MINUTES != 0
        or appointment_date.second != 0
        or appointment_date.microsecond != 0
    ):
        raise HTTPException(
            status_code=400,
            detail="Appointments must start at 30-minute intervals."
        )

    # Check that appointment is in the future
    current_time = datetime.now(HOSPITAL_TIMEZONE).replace(
        tzinfo=None
    )

    if appointment_date <= current_time:
        raise HTTPException(
            status_code=400,
            detail="Please select a future appointment slot."
        )

    return appointment_date


def generate_daily_slots(appointment_day: date):
    """
    Generate all 18 appointment slots for one day.
    """

    slots = []

    current_datetime = datetime.combine(
        appointment_day,
        WORKING_START
    )

    end_datetime = datetime.combine(
        appointment_day,
        WORKING_END
    )

    while current_datetime < end_datetime:

        slot_end = current_datetime + timedelta(
            minutes=SLOT_DURATION_MINUTES
        )

        slots.append({
            "start": current_datetime,
            "end": slot_end
        })

        current_datetime = slot_end

    return slots
# =================================
# HOME AND HEALTH APIs
# =================================

@app.get("/")
def home():
    return {
        "message": "Welcome to HealthAssist AI",
        "status": "Running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/db-check")
def database_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"database": "Connected successfully"}
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Database connection failed"
        )

# =================================
# PATIENT CRUD APIs
# =================================

@app.post("/patients/", response_model=PatientResponse)
def create_patient(
    patient: PatientCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    db_patient = models.Patient(
        name=patient.name,
        email=patient.email,
        phone=patient.phone
    )

    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)

    return db_patient



@app.get("/patients/", response_model=list[PatientResponse])
def get_patients(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "admin":
        return db.query(models.Patient).all()

    if current_user.role == "patient":
        patient = db.query(models.Patient).filter(
            models.Patient.id == current_user.patient_id
        ).first()

        if not patient:
            raise HTTPException(
                status_code=404,
                detail="Patient profile not found."
            )

        # Patients receive only their own profile.
        return [patient]

    raise HTTPException(status_code=403, detail="Access denied.")

# =================================
# TOTAL PATIENT COUNT
# =================================

@app.get("/patients/count")
def get_total_patient_count(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    total = db.query(models.Patient).count()

    return {
        "total_patients": total
    }

@app.get("/patients/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "patient":
        if current_user.patient_id != patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only access your own patient profile."
            )
    elif current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    return patient


@app.put("/patients/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "patient":
        if current_user.patient_id != patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only update your own patient profile."
            )

    elif current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found."
        )

    # Patients can update their name and phone.
    patient.name = patient_data.name
    patient.phone = patient_data.phone

    # Only administrators can change the email.
    if current_user.role == "admin":
        new_email = str(patient_data.email).lower()

        existing_user = db.query(models.User).filter(
            models.User.patient_id == patient_id
        ).first()

        if existing_user:
            email_taken = db.query(models.User).filter(
                models.User.email == new_email,
                models.User.id != existing_user.id
            ).first()

            if email_taken:
                raise HTTPException(
                    status_code=409,
                    detail="This email is already used by another account."
                )

            existing_user.email = new_email

        patient.email = new_email

    db.commit()
    db.refresh(patient)

    return patient


@app.delete("/patients/{patient_id}")
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    db.delete(patient)
    db.commit()

    return {"message": "Patient deleted successfully."}

# =================================
# DOCTOR CRUD APIs
# =================================

@app.post("/doctors/", response_model=DoctorResponse)
def create_doctor(
    doctor: DoctorCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    db_doctor = models.Doctor(
        name=doctor.name,
        specialization=doctor.specialization,
        available=True
    )

    db.add(db_doctor)
    db.commit()
    db.refresh(db_doctor)

    return db_doctor


@app.get("/doctors/", response_model=list[DoctorResponse])
def get_doctors(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Doctor).all()


@app.get("/doctors/{doctor_id}", response_model=DoctorResponse)
def get_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")

    return doctor


@app.put("/doctors/{doctor_id}", response_model=DoctorResponse)
def update_doctor(
    doctor_id: int,
    doctor_data: DoctorUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")

    doctor.name = doctor_data.name
    doctor.specialization = doctor_data.specialization
    doctor.available = doctor_data.available

    db.commit()
    db.refresh(doctor)

    return doctor


@app.delete("/doctors/{doctor_id}")
def delete_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")

    db.delete(doctor)
    db.commit()

    return {"message": "Doctor deleted successfully."}

# =================================
# DOCTOR AVAILABILITY CHECK API
# =================================

@app.get("/doctors/{doctor_id}/availability")
def check_doctor_availability(
    doctor_id: int,
    appointment_date: datetime,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    if not doctor.available:
        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "appointment_date": appointment_date,
            "available": False,
            "message": "Doctor is currently unavailable"
        }

    appointment_date = normalize_appointment_datetime(
        appointment_date
    )

    existing_appointment = db.query(
        models.Appointment
    ).filter(
        models.Appointment.doctor_id == doctor_id,
        models.Appointment.appointment_date == appointment_date,
        models.Appointment.status.in_(
            ACTIVE_APPOINTMENT_STATUSES
        )
    ).first()

    if existing_appointment:
        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "appointment_date": appointment_date,
            "available": False,
            "message": "This time slot is already booked"
        }

    return {
        "doctor_id": doctor.id,
        "doctor_name": doctor.name,
        "appointment_date": appointment_date,
        "available": True,
        "message": "Doctor is available for this time slot"
    }

# =================================
# DOCTOR DAILY APPOINTMENT SLOTS API
# =================================

@app.get("/doctors/{doctor_id}/slots")
def get_doctor_slots(
    doctor_id: int,
    appointment_day: date,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    # Check doctor
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Sunday is a non-working day
    if appointment_day.weekday() == 6:
        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "appointment_day": appointment_day,
            "slots": [],
            "message": "Appointments are not available on Sundays."
        }

    # Doctor's general availability
    if not doctor.available:
        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "appointment_day": appointment_day,
            "slots": [],
            "message": "Doctor is currently unavailable."
        }

    # Generate all 18 slots
    daily_slots = generate_daily_slots(appointment_day)

    day_start = datetime.combine(
        appointment_day,
        WORKING_START
    )

    day_end = datetime.combine(
        appointment_day,
        WORKING_END
    )

    # Retrieve existing active appointments
    existing_appointments = db.query(
        models.Appointment
    ).filter(
        models.Appointment.doctor_id == doctor_id,
        models.Appointment.appointment_date >= day_start,
        models.Appointment.appointment_date < day_end,
        models.Appointment.status.in_(
            ACTIVE_APPOINTMENT_STATUSES
        )
    ).all()

    booked_times = {
        appointment.appointment_date
        for appointment in existing_appointments
    }

    # Prepare slot availability
    result = []

    current_time = datetime.now(
        HOSPITAL_TIMEZONE
    ).replace(tzinfo=None)

    for slot in daily_slots:

        slot_start = slot["start"]
        slot_end = slot["end"]

        is_available = (
            slot_start not in booked_times
            and slot_start > current_time
        )

        result.append({
            "start_time": slot_start,
            "end_time": slot_end,
            "available": is_available,
            "status": (
                "available" if is_available else "booked"
            )
        })

    return {
        "doctor_id": doctor.id,
        "doctor_name": doctor.name,
        "appointment_day": appointment_day,
        "total_slots": len(result),
        "available_slots": sum(
            1 for slot in result if slot["available"]
        ),
        "slots": result
    }
# =================================
# APPOINTMENT CRUD APIs
# =================================

# 1. Create Appointment

@app.post("/appointments/", response_model=AppointmentResponse)
def create_appointment(
    appointment: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    # Patients can book only for themselves.
    if current_user.role == "patient":
        patient_id = current_user.patient_id

    elif current_user.role == "admin":
        patient_id = appointment.patient_id

    else:
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    # Check patient
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Check doctor
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == appointment.doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    if not doctor.available:
        raise HTTPException(
            status_code=400,
            detail="Doctor is currently unavailable"
        )

    # Validate appointment date and time
    appointment_date = validate_appointment_slot(
        appointment.appointment_date
    )
    
    # Check doctor availability, including overlapping slots
    if not is_booking_slot_available(
        db=db,
        doctor_id=doctor.id,
        appointment_datetime=appointment_date
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "This doctor already has an appointment "
                "during this time."
            )
        )

    # Check whether THIS patient has another overlapping appointment.
    # patient_id comes from the JWT for patients.
    # For admins, it comes from the selected patient.
    if not is_patient_slot_available(
        db=db,
        patient_id=patient_id,
        appointment_datetime=appointment_date
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "This patient already has another appointment "
                "during this time."
            )
        )


    new_appointment = models.Appointment(
        patient_id=patient_id,
        doctor_id=doctor.id,
        appointment_date=appointment_date,
        status="pending"
    )

    db.add(new_appointment)
    db.commit()
    db.refresh(new_appointment)

    return new_appointment

# 2. Get All Appointments

@app.get("/appointments/", response_model=list[AppointmentResponse])
def get_appointments(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    query = db.query(models.Appointment)

    if current_user.role == "patient":
        query = query.filter(
            models.Appointment.patient_id == current_user.patient_id
        )
    elif current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    return query.order_by(
        models.Appointment.appointment_date.desc()
    ).all()


# 3. Get Appointment By ID

@app.get(
    "/appointments/{appointment_id}",
    response_model=AppointmentResponse
)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # Patients can view only their own appointments.
    if current_user.role == "patient":
        if appointment.patient_id != current_user.patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only access your own appointments."
            )

    elif current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    return appointment
# Admin: Update appointment status only

@app.patch("/appointments/{appointment_id}/status")
def update_appointment_status(
    appointment_id: int,
    request: AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Only admin can change appointment status
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can update appointment status."
        )

    allowed_statuses = [
        "pending",
        "confirmed",
        "completed",
        "cancelled"
    ]

    new_status = request.status.strip().lower()

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid appointment status."
        )

    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found."
        )

    appointment.status = new_status

    db.commit()
    db.refresh(appointment)

    return {
        "message": "Appointment status updated successfully.",
        "appointment": appointment
    }
# 4. Update Appointment

@app.put("/appointments/{appointment_id}", response_model=AppointmentResponse)
def update_appointment(
    appointment_id: int,
    appointment: AppointmentUpdateRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # 1. Find existing appointment
    existing_appointment = db.query(
        models.Appointment
    ).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not existing_appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found."
        )

    # 2. Verify ownership and determine the patient ID
    if current_user.role == "patient":

        if existing_appointment.patient_id != current_user.patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only update your own appointments."
            )

        # Never accept a different patient ID from a patient request.
        patient_id = current_user.patient_id

        # Patients cannot change appointment status directly.
        new_status = existing_appointment.status

    elif current_user.role == "admin":

        if appointment.patient_id is None:
            raise HTTPException(
                status_code=400,
                detail="Please select a patient for this appointment."
            )

        patient_id = appointment.patient_id
        new_status = appointment.status or existing_appointment.status

    else:
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    # 3. Check patient
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found."
        )

    # 4. Check doctor
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == appointment.doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found."
        )

    if not doctor.available:
        raise HTTPException(
            status_code=400,
            detail="Doctor is currently unavailable."
        )

    # 5. Validate appointment date
    appointment_date = validate_appointment_slot(
        appointment.appointment_date
    )

    # 6. Check doctor availability
    if not is_booking_slot_available(
        db=db,
        doctor_id=doctor.id,
        appointment_datetime=appointment_date,
        exclude_appointment_id=appointment_id
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "This doctor already has an appointment "
                "during this time."
            )
        )

    # 7. Check patient availability
    if not is_patient_slot_available(
        db=db,
        patient_id=patient_id,
        appointment_datetime=appointment_date,
        exclude_appointment_id=appointment_id
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "This patient already has another appointment "
                "during this time."
            )
        )

    # 8. Update appointment
    existing_appointment.patient_id = patient_id
    existing_appointment.doctor_id = doctor.id
    existing_appointment.appointment_date = appointment_date
    existing_appointment.status = new_status

    db.commit()
    db.refresh(existing_appointment)

    return existing_appointment

# 5. Delete Appointment
@app.delete("/appointments/{appointment_id}")
def delete_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # =================================
    # AUTHORIZATION / OWNERSHIP CHECK
    # =================================

    if current_user.role == "patient":

        if appointment.patient_id != current_user.patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only cancel your own appointments."
            )

    elif current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    # =================================
# CANCEL APPOINTMENT
# =================================

    if appointment.status not in ACTIVE_APPOINTMENT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="This appointment is no longer active."
        )

    appointment.status = "cancelled"

    db.commit()
    db.refresh(appointment)

    return {
        "message": "Appointment cancelled successfully.",
        "appointment_id": appointment.id,
        "status": appointment.status
    }

# =================================
# STAFF REQUEST CRUD APIs
# =================================

# 1. Create Staff Request

@app.post(
    "/staff-requests/",
    response_model=StaffRequestResponse
)
def create_staff_request(
    request: StaffRequestCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "patient":
        patient_id = current_user.patient_id

    elif current_user.role == "admin":
        patient_id = request.patient_id

    else:
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    if patient_id is not None:
        patient = db.query(models.Patient).filter(
            models.Patient.id == patient_id
        ).first()

        if not patient:
            raise HTTPException(
                status_code=404,
                detail="Patient not found."
            )

    new_request = models.StaffRequest(
        patient_id=patient_id,
        query=request.query,
        status="pending"
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return new_request


# 2. Get All Staff Requests

@app.get("/staff-requests/", response_model=list[StaffRequestResponse])
def get_staff_requests(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    query = db.query(models.StaffRequest)

    if current_user.role == "patient":
        query = query.filter(
            models.StaffRequest.patient_id == current_user.patient_id
        )
    elif current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    return query.order_by(
        models.StaffRequest.created_at.desc()
    ).all()


# 3. Get Staff Request By ID

@app.get(
    "/staff-requests/{request_id}",
    response_model=StaffRequestResponse
)
def get_staff_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    staff_request = db.query(models.StaffRequest).filter(
        models.StaffRequest.id == request_id
    ).first()

    if not staff_request:
        raise HTTPException(
            status_code=404,
            detail="Staff request not found."
        )

    if current_user.role == "patient":
        if staff_request.patient_id != current_user.patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only view your own staff requests."
            )

    elif current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    return staff_request


# 4. Update Staff Request
@app.put(
    "/staff-requests/{request_id}",
    response_model=StaffRequestResponse
)
def update_staff_request(
    request_id: int,
    request_data: StaffRequestUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    request = db.query(models.StaffRequest).filter(
        models.StaffRequest.id == request_id
    ).first()

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Staff request not found"
        )

    if request_data.patient_id is not None:
        patient = db.query(models.Patient).filter(
            models.Patient.id == request_data.patient_id
        ).first()

        if not patient:
            raise HTTPException(
                status_code=404,
                detail="Patient not found"
            )

    request.patient_id = request_data.patient_id
    request.query = request_data.query
    request.status = request_data.status

    db.commit()
    db.refresh(request)

    return request


# 5. Delete Staff Request
@app.delete("/staff-requests/{request_id}")
def delete_staff_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    request = db.query(models.StaffRequest).filter(
        models.StaffRequest.id == request_id
    ).first()

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Staff request not found"
        )

    db.delete(request)
    db.commit()

    return {"message": "Staff request deleted successfully"}


# =================================
# HEALTHCARE SERVICE CRUD APIs
# =================================

# 1. Create Healthcare Service
@app.post("/services/", response_model=HealthcareServiceResponse)
def create_healthcare_service(
    service: HealthcareServiceCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    new_service = models.HealthcareService(
        name=service.name,
        department=service.department,
        description=service.description,
        available=service.available
    )

    db.add(new_service)
    db.commit()
    db.refresh(new_service)

    return new_service


# 2. Get All Healthcare Services
@app.get("/services/", response_model=list[HealthcareServiceResponse])
def get_healthcare_services(db: Session = Depends(get_db),current_user: models.User = Depends(get_current_user)):
    return db.query(models.HealthcareService).all()


# 3. Get Healthcare Service By ID
@app.get("/services/{service_id}", response_model=HealthcareServiceResponse)
def get_healthcare_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    service = db.query(models.HealthcareService).filter(
        models.HealthcareService.id == service_id
    ).first()

    if not service:
        raise HTTPException(
            status_code=404,
            detail="Healthcare service not found"
        )

    return service


# 4. Update Healthcare Service
@app.put("/services/{service_id}", response_model=HealthcareServiceResponse)
def update_healthcare_service(
    service_id: int,
    service_data: HealthcareServiceUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    service = db.query(models.HealthcareService).filter(
        models.HealthcareService.id == service_id
    ).first()

    if not service:
        raise HTTPException(
            status_code=404,
            detail="Healthcare service not found"
        )

    service.name = service_data.name
    service.department = service_data.department
    service.description = service_data.description
    service.available = service_data.available

    db.commit()
    db.refresh(service)

    return service


# 5. Delete Healthcare Service
@app.delete("/services/{service_id}")
def delete_healthcare_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    service = db.query(models.HealthcareService).filter(
        models.HealthcareService.id == service_id
    ).first()

    if not service:
        raise HTTPException(
            status_code=404,
            detail="Healthcare service not found"
        )

    db.delete(service)
    db.commit()

    return {"message": "Healthcare service deleted successfully"}


# =================================
# AI DOCTOR AVAILABILITY HELPERS
# =================================

def extract_requested_date(message: str):
    """
    Extract supported dates from natural language.

    Supported:
    - today
    - tomorrow
    - day after tomorrow
    - YYYY-MM-DD
    - DD/MM/YYYY
    - DD-MM-YYYY
    - 20 December 2026
    - December 20, 2026
    """

    message_lower = message.lower()

    today = datetime.now(HOSPITAL_TIMEZONE).date()

    if re.search(r"\bday after tomorrow\b", message_lower):
        return today + timedelta(days=2)

    if re.search(r"\btomorrow\b", message_lower):
        return today + timedelta(days=1)

    if re.search(r"\btoday\b", message_lower):
        return today

    # YYYY-MM-DD
    iso_match = re.search(
        r"\b(\d{4})-(\d{2})-(\d{2})\b",
        message
    )

    if iso_match:
        try:
            return date(
                int(iso_match.group(1)),
                int(iso_match.group(2)),
                int(iso_match.group(3))
            )
        except ValueError:
            return None

    
    # DD/MM/YYYY, DD-MM-YYYY,
    # DD/MM/YY or DD-MM-YY

    indian_match = re.search(
        r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2}|\d{4})\b",
        message
    )

    if indian_match:
        try:
            year = int(indian_match.group(3))

            if year < 100:
                year += 2000

            return date(
                year,
                int(indian_match.group(2)),
                int(indian_match.group(1))
            )

        except ValueError:
            return None


    # Written dates
    date_formats = [
        "%d %B %Y",
        "%d %b %Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %B",
        "%d %b",
    ]

    for date_format in date_formats:

        for match in re.finditer(
            r"\b(?:\d{1,2}\s+[A-Za-z]+\s+\d{4}|"
            r"[A-Za-z]+\s+\d{1,2},?\s+\d{4}|"
            r"\d{1,2}\s+[A-Za-z]+)\b",
            message
        ):

            try:
                parsed = datetime.strptime(
                    match.group(0),
                    date_format
                )

                year = (
                    parsed.year
                    if "%Y" in date_format
                    else today.year
                )

                return date(year, parsed.month, parsed.day)

            except ValueError:
                continue

    return None


def normalize_doctor_name(value: str):
    """
    Normalize names to make doctor matching easier.
    """

    value = value.lower()

    value = re.sub(
        r"\bdr\b",
        "",
        value
    )

    value = re.sub(
        r"[^a-z0-9\s]",
        " ",
        value
    )

    return " ".join(value.split())



def find_matching_doctors(message: str, doctors: list):
    """
    Match doctors using full names, unique first names,
    unique last names, or specializations.
    """

    normalized_message = normalize_doctor_name(message)

    # 1. First try matching complete registered names.
    exact_matches = []

    for doctor in doctors:
        doctor_name = normalize_doctor_name(doctor.name)

        if (
            doctor_name
            and re.search(
                rf"\b{re.escape(doctor_name)}\b",
                normalized_message
            )
        ):
            exact_matches.append(doctor)

    if exact_matches:
        return exact_matches

    # 2. Try matching a unique first or last name.
    name_matches = []

    for doctor in doctors:
        doctor_name = normalize_doctor_name(doctor.name)
        name_parts = doctor_name.split()

        if len(name_parts) < 2:
            continue

        first_name = name_parts[0]
        last_name = name_parts[-1]

        first_matches = re.search(
            rf"\b{re.escape(first_name)}\b",
            normalized_message
        )

        last_matches = re.search(
            rf"\b{re.escape(last_name)}\b",
            normalized_message
        )

        if first_matches or last_matches:
            name_matches.append(doctor)

    # Only accept a first/last name if it identifies
    # exactly one registered doctor.
    if len(name_matches) == 1:
        return name_matches

    if len(name_matches) > 1:
        return []

    # 3. Try matching specialization.
    specialization_matches = []

    for doctor in doctors:
        specialization = normalize_doctor_name(
            doctor.specialization
        )

        if (
            specialization
            and re.search(
                rf"\b{re.escape(specialization)}\b",
                normalized_message
            )
        ):
            specialization_matches.append(doctor)

    return specialization_matches


# =================================
# RETRIEVE REAL DOCTOR SLOTS
# =================================

def retrieve_doctor_slots(
    doctor,
    appointment_day: date,
    db: Session
):
    """
    Retrieve actual doctor availability from PostgreSQL.

    Uses 30-minute appointment durations and checks
    overlapping appointments.
    """

    if not doctor.available:

        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "date": appointment_day.isoformat(),
            "doctor_available": False,
            "available_slots": [],
            "message": "Doctor is currently unavailable."
        }

    if appointment_day.weekday() == 6:

        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "date": appointment_day.isoformat(),
            "doctor_available": True,
            "available_slots": [],
            "message": "Appointments are not available on Sundays."
        }

    daily_slots = generate_daily_slots(appointment_day)

    day_start = datetime.combine(
        appointment_day,
        WORKING_START
    )

    day_end = datetime.combine(
        appointment_day,
        WORKING_END
    )

    # Include appointments that started shortly before
    # working hours but may overlap the first slot.
    search_start = day_start - timedelta(
        minutes=SLOT_DURATION_MINUTES
    )

    existing_appointments = db.query(
        models.Appointment
    ).filter(
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.appointment_date >= search_start,
        models.Appointment.appointment_date < day_end,
        models.Appointment.status.in_(
            ACTIVE_APPOINTMENT_STATUSES
        )
    ).all()

    current_time = datetime.now(
        HOSPITAL_TIMEZONE
    ).replace(tzinfo=None)

    available_slots = []
    booked_slots = []

    for slot in daily_slots:

        slot_start = slot["start"]
        slot_end = slot["end"]

        is_booked = False

        for appointment in existing_appointments:

            existing_start = normalize_appointment_datetime(
                appointment.appointment_date
            )

            existing_end = existing_start + timedelta(
                minutes=SLOT_DURATION_MINUTES
            )

            # Check interval overlap.
            if (
                existing_start < slot_end
                and existing_end > slot_start
            ):
                is_booked = True
                break

        is_future = slot_start > current_time

        slot_information = {
            "start_time": slot_start.strftime("%I:%M %p"),
            "end_time": slot_end.strftime("%I:%M %p"),
        }

        if not is_booked and is_future:

            available_slots.append(slot_information)

        else:

            booked_slots.append({
                **slot_information,
                "status": (
                    "booked" if is_booked else "past"
                )
            })

    return {
        "doctor_id": doctor.id,
        "doctor_name": doctor.name,
        "specialization": doctor.specialization,
        "date": appointment_day.isoformat(),
        "doctor_available": True,
        "total_slots": len(daily_slots),
        "available_slots": available_slots,
        "booked_slots": booked_slots,
        "available_slot_count": len(available_slots),
        "message": (
            "Availability retrieved from hospital appointment records."
        )
    }

def is_booking_request(message: str) -> bool:
    """
    Detect whether the patient wants to book an appointment.
    """
    booking_patterns = [
        r"\bbook\b",
        r"\bbooking\b",
        r"\bschedule an appointment\b",
        r"\bmake an appointment\b",
        r"\bwant an appointment\b",
        r"\bneed an appointment\b",
        r"\bappointment with\b",
    ]

    message_lower = message.lower()

    return any(
        re.search(pattern, message_lower)
        for pattern in booking_patterns
    )


def get_active_chat_session(db: Session, session_id: str):
    """
    Retrieve the patient session and check whether it has expired.
    """
    if not session_id:
        return None

    chat_session = (
        db.query(models.AIChatSession)
        .filter(
            models.AIChatSession.session_id == session_id
        )
        .first()
    )

    if not chat_session:
        return None

    now = datetime.now(HOSPITAL_TIMEZONE)
    expiry = chat_session.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=HOSPITAL_TIMEZONE)

    if expiry <= now:
        return None

    return chat_session


def get_collecting_booking(db: Session, session_id: str):
    """
    Retrieve an incomplete booking request for this chat session.
    """
    if not session_id:
        return None

    now = datetime.now(HOSPITAL_TIMEZONE)

    return (
        db.query(models.PendingAIAction)
        .filter(
            models.PendingAIAction.session_id == session_id,
            models.PendingAIAction.action_type == "booking",
            models.PendingAIAction.status == "collecting",
            models.PendingAIAction.expires_at > now
        )
        .order_by(models.PendingAIAction.created_at.desc())
        .first()
    )
# =================================
# AI APPOINTMENT CANCELLATION HELPERS
# =================================

def is_cancellation_request(message: str) -> bool:
    """
    Detect whether the patient wants to cancel an appointment.
    """

    cancellation_patterns = [
        r"\bcancel\b",
        r"\bcancellation\b",
        r"\bcancel my appointment\b",
        r"\bcancel the appointment\b",
        r"\bi don't want the appointment\b",
        r"\bi do not want the appointment\b"
    ]

    message_lower = message.lower()

    return any(
        re.search(pattern, message_lower)
        for pattern in cancellation_patterns
    )


def get_patient_active_appointments(
    db: Session,
    patient_id: int
):
    """
    Retrieve only this patient's active appointments.
    """

    return (
        db.query(models.Appointment)
        .filter(
            models.Appointment.patient_id == patient_id,
            models.Appointment.status.in_(
                ACTIVE_APPOINTMENT_STATUSES
            )
        )
        .order_by(
            models.Appointment.appointment_date.asc()
        )
        .all()
    )
def get_collecting_cancellation(
    db: Session,
    session_id: str
):
    """
    Retrieve an appointment cancellation request awaiting selection.
    """

    now = datetime.now(HOSPITAL_TIMEZONE)

    return (
        db.query(models.PendingAIAction)
        .filter(
            models.PendingAIAction.session_id == session_id,
            models.PendingAIAction.action_type == "cancellation",
            models.PendingAIAction.status == "collecting",
            models.PendingAIAction.expires_at > now
        )
        .order_by(
            models.PendingAIAction.created_at.desc()
        )
        .first()
    )

def format_patient_appointments(
    db: Session,
    appointments
):
    """
    Format appointments for the AI cancellation response.
    """

    appointment_list = []

    for appointment in appointments:

        doctor = db.query(models.Doctor).filter(
            models.Doctor.id == appointment.doctor_id
        ).first()

        appointment_list.append({
            "appointment_id": appointment.id,
            "doctor_name": (
                doctor.name if doctor else "Unknown doctor"
            ),
            "appointment_date": (
                appointment.appointment_date.isoformat()
            ),
            "status": appointment.status
        })

    return appointment_list

def find_booking_doctor(db: Session, doctor_name: str):
    """
    Match the extracted doctor name with a registered doctor.
    """
    if not doctor_name:
        return None

    doctors = db.query(models.Doctor).all()

    requested_name = normalize_doctor_name(doctor_name)

    matches = []

    for doctor in doctors:
        registered_name = normalize_doctor_name(doctor.name)

        if (
            requested_name == registered_name
            or requested_name in registered_name
            or registered_name in requested_name
        ):
            matches.append(doctor)

    if len(matches) == 1:
        return matches[0]

    return None


def is_booking_slot_available(
    db: Session,
    doctor_id: int,
    appointment_datetime: datetime,
    exclude_action_id=None,
    exclude_appointment_id=None
):
    """
    Check overlapping active appointments,
    pending AI bookings and pending AI rescheduling requests.
    """

    requested_start = normalize_appointment_datetime(
        appointment_datetime
    )

    requested_end = requested_start + timedelta(
        minutes=SLOT_DURATION_MINUTES
    )


  # =================================
    # 1. CHECK EXISTING APPOINTMENTS
    # =================================

    appointment_query = (
        db.query(models.Appointment)
        .filter(
            models.Appointment.doctor_id == doctor_id,
            models.Appointment.status.in_(
                ACTIVE_APPOINTMENT_STATUSES
            ),
            models.Appointment.appointment_date < requested_end,
            models.Appointment.appointment_date
            > requested_start - timedelta(
                minutes=SLOT_DURATION_MINUTES
            )
        )
    )

    if exclude_appointment_id is not None:

        appointment_query = appointment_query.filter(
            models.Appointment.id != exclude_appointment_id
        )

    appointments = appointment_query.all()

    for appointment in appointments:

        existing_start = normalize_appointment_datetime(
            appointment.appointment_date
        )

        existing_end = existing_start + timedelta(
            minutes=SLOT_DURATION_MINUTES
        )

        if (
            existing_start < requested_end
            and existing_end > requested_start
        ):
            return False

    # =================================
    # 2. CHECK PENDING AI ACTIONS
    # =================================

    now = datetime.now(HOSPITAL_TIMEZONE)

    pending_actions = (
        db.query(models.PendingAIAction)
        .filter(
            models.PendingAIAction.action_type.in_([
                "booking",
                "rescheduling"
            ]),
            models.PendingAIAction.status == "pending"
        )
        .all()
    )

    for action in pending_actions:

        # Ignore the current action.
        if (
            exclude_action_id is not None
            and action.id == exclude_action_id
        ):
            continue

        expiry = action.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(
                tzinfo=HOSPITAL_TIMEZONE
            )

        if expiry <= now:
            continue

        action_data = action.action_data or {}

        if action_data.get("doctor_id") != doctor_id:
            continue

        # Booking uses appointment_datetime.
        # Rescheduling uses new_appointment_datetime.
        stored_datetime = (
            action_data.get("appointment_datetime")
            if action.action_type == "booking"
            else action_data.get("new_appointment_datetime")
        )

        if not stored_datetime:
            continue

        try:

            existing_start = datetime.fromisoformat(
                stored_datetime
            )

            existing_start = normalize_appointment_datetime(
                existing_start
            )

        except (ValueError, TypeError):
            continue

        existing_end = existing_start + timedelta(
            minutes=SLOT_DURATION_MINUTES
        )

        if (
            existing_start < requested_end
            and existing_end > requested_start
        ):
            return False

    return True


def is_patient_slot_available(
    db: Session,
    patient_id: int,
    appointment_datetime: datetime,
    exclude_appointment_id=None,
    exclude_action_id=None
):
    """
    Prevent a patient from having overlapping appointments,
    even when the appointments are with different doctors.

    Also checks pending AI booking and rescheduling actions.
    """

    requested_start = normalize_appointment_datetime(
        appointment_datetime
    )

    requested_end = requested_start + timedelta(
        minutes=SLOT_DURATION_MINUTES
    )

    # 1. Check existing active appointments for this patient.
    query = db.query(models.Appointment).filter(
        models.Appointment.patient_id == patient_id,
        models.Appointment.status.in_(
            ACTIVE_APPOINTMENT_STATUSES
        ),
        models.Appointment.appointment_date < requested_end,
        models.Appointment.appointment_date
        > requested_start - timedelta(
            minutes=SLOT_DURATION_MINUTES
        )
    )

    # Ignore the original appointment during rescheduling.
    if exclude_appointment_id is not None:
        query = query.filter(
            models.Appointment.id != exclude_appointment_id
        )

    existing_appointments = query.all()

    for existing in existing_appointments:
        existing_start = normalize_appointment_datetime(
            existing.appointment_date
        )

        existing_end = existing_start + timedelta(
            minutes=SLOT_DURATION_MINUTES
        )

        if (
            existing_start < requested_end
            and existing_end > requested_start
        ):
            return False

    # 2. Check pending AI booking/rescheduling actions.
    now = datetime.now(HOSPITAL_TIMEZONE)

    pending_actions = db.query(
        models.PendingAIAction
    ).filter(
        models.PendingAIAction.patient_id == patient_id,
        models.PendingAIAction.action_type.in_([
            "booking",
            "rescheduling"
        ]),
        models.PendingAIAction.status == "pending"
    ).all()

    for action in pending_actions:

        if (
            exclude_action_id is not None
            and action.id == exclude_action_id
        ):
            continue

        expiry = action.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(
                tzinfo=HOSPITAL_TIMEZONE
            )

        if expiry <= now:
            continue

        action_data = action.action_data or {}

        stored_datetime = (
            action_data.get("appointment_datetime")
            if action.action_type == "booking"
            else action_data.get("new_appointment_datetime")
        )

        if not stored_datetime:
            continue

        try:
            existing_start = normalize_appointment_datetime(
                datetime.fromisoformat(stored_datetime)
            )
        except (ValueError, TypeError):
            continue

        existing_end = existing_start + timedelta(
            minutes=SLOT_DURATION_MINUTES
        )

        if (
            existing_start < requested_end
            and existing_end > requested_start
        ):
            return False

    return True

# =================================
# AI APPOINTMENT BOOKING HELPERS
# =================================

def get_booking_prompt(action_data):
    """
    Return the missing appointment details.
    """

    missing = []

    if not action_data.get("doctor_name"):
        missing.append("doctor's name")

    if not action_data.get("appointment_date"):
        missing.append("appointment date")

    if not action_data.get("appointment_time"):
        missing.append("appointment time")

    if missing:
        return (
            "I'd be happy to help book your appointment. "
            "Please provide your " + ", ".join(missing) + "."
        )

    return None


def get_booking_datetime(action_data):
    """
    Convert stored date and time into a datetime.
    """

    appointment_day = date.fromisoformat(
        action_data["appointment_date"]
    )

    appointment_time = time.fromisoformat(
        action_data["appointment_time"]
    )

    return datetime.combine(
        appointment_day,
        appointment_time
    )

# =================================
# AI APPOINTMENT RESCHEDULING HELPERS
# =================================

def is_rescheduling_request(message: str) -> bool:
    """
    Detect requests to change an existing appointment.
    """
    return bool(
        re.search(
            r"\b(reschedule|rescheduling|postpone|postponing|"
            r"move my appointment|change my appointment|"
            r"change the appointment|shift my appointment)\b",
            message.lower()
        )
    )


def get_collecting_rescheduling(
    db: Session,
    session_id: str
):
    """
    Retrieve an unfinished rescheduling request
    belonging to the current chat session.
    """
    now = datetime.now(HOSPITAL_TIMEZONE)

    actions = db.query(
        models.PendingAIAction
    ).filter(
        models.PendingAIAction.session_id == session_id,
        models.PendingAIAction.action_type == "rescheduling",
        models.PendingAIAction.status == "collecting"
    ).order_by(
        models.PendingAIAction.created_at.desc()
    ).all()

    for action in actions:

        expiry = action.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(
                tzinfo=HOSPITAL_TIMEZONE
            )

        if expiry > now:
            return action

        action.status = "expired"

    db.commit()

    return None


def get_patient_upcoming_appointments(
    db: Session,
    patient_id: int
):
    """
    Retrieve only upcoming active appointments
    belonging to the identified patient.
    """
    appointments = get_patient_active_appointments(
        db,
        patient_id
    )

    now = datetime.now(
        HOSPITAL_TIMEZONE
    ).replace(tzinfo=None)

    upcoming_appointments = []

    for appointment in appointments:

        appointment_datetime = normalize_appointment_datetime(
            appointment.appointment_date
        )

        if appointment_datetime > now:
            upcoming_appointments.append(appointment)

    return upcoming_appointments


# =================================
# AI CHAT API
# =================================

@app.post("/ai/chat")
async def ai_chat(
    request: AIChatRequest,
    current_patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db)
):

    try:

        message = request.message.strip()

        if not message:
            raise HTTPException(
                status_code=400,
                detail="Message cannot be empty."
            )

        session_id = request.session_id

        chat_session = None
        collecting_action = None
        collecting_cancellation = None
        collecting_rescheduling = None

        if session_id:
            chat_session = get_active_chat_session(
                db,
                session_id
            )

            # Verify that the AI session exists.
            if not chat_session:
                raise HTTPException(
                    status_code=401,
                    detail="AI session not found or expired. Please start a new chat."
                )

            # Verify that the session belongs to the authenticated patient.
            if chat_session.patient_id != current_patient.id:
                raise HTTPException(
                    status_code=403,
                    detail="You cannot access another patient's AI session."
                )

        if chat_session:
            collecting_action = get_collecting_booking(
                db,
                session_id
            )

            collecting_cancellation = get_collecting_cancellation(
                db,
                session_id
            )

            collecting_rescheduling = get_collecting_rescheduling(
                db,
                session_id
            )

                
        # =================================
        # AI APPOINTMENT RESCHEDULING
        # =================================

        rescheduling_requested = is_rescheduling_request(message)

        rescheduling_in_progress = (
            collecting_rescheduling is not None
        )

        if (
            rescheduling_requested
            or rescheduling_in_progress
        ):

            # Patient identification is required.
            if not chat_session:
                raise HTTPException(
                    status_code=401,
                    detail="Your secure AI session is not ready. Please refresh the page."
                )

            # Retrieve upcoming active appointments.
            appointments = get_patient_upcoming_appointments(
                db,
                chat_session.patient_id
            )

            if not appointments:

                return {
                    "reply": (
                        "You don't have any upcoming active "
                        "appointments to reschedule."
                    ),
                    "rescheduling_status": "no_upcoming_appointments"
                }

            # ---------------------------------
            # CREATE OR RETRIEVE RESCHEDULING ACTION
            # ---------------------------------

            if collecting_rescheduling:

                action = collecting_rescheduling
                action_data = dict(action.action_data or {})

            else:

                action_data = {}

                action = models.PendingAIAction(
                    session_id=session_id,
                    patient_id=chat_session.patient_id,
                    action_type="rescheduling",
                    action_data={},
                    status="collecting",
                    expires_at=(
                        datetime.now(HOSPITAL_TIMEZONE)
                        + timedelta(minutes=15)
                    )
                )

                db.add(action)
                db.flush()

            # ---------------------------------
            # SELECT ORIGINAL APPOINTMENT
            # ---------------------------------

            selected_appointment = None

            if action_data.get("appointment_id"):

                selected_appointment = next(
                    (
                        appointment
                        for appointment in appointments
                        if appointment.id == action_data["appointment_id"]
                    ),
                    None
                )

                if not selected_appointment:

                    action.status = "expired"
                    db.commit()

                    return {
                        "reply": (
                            "The appointment selected earlier is no "
                            "longer available for rescheduling. "
                            "Please start again."
                        ),
                        "rescheduling_status": "appointment_not_found"
                    }

            elif len(appointments) == 1:

                selected_appointment = appointments[0]

            else:

                selection = message.strip()

                if selection.isdigit():

                    selected_id = int(selection)

                    selected_appointment = next(
                        (
                            appointment
                            for appointment in appointments
                            if appointment.id == selected_id
                        ),
                        None
                    )

                    if not selected_appointment:

                        appointment_details = format_patient_appointments(
                            db,
                            appointments
                        )

                        appointment_text = "\n".join(
                            [
                                (
                                    f"Appointment ID: {item['appointment_id']} | "
                                    f"Doctor: {item['doctor_name']} | "
                                    f"Date: {item['appointment_date']} | "
                                    f"Status: {item['status']}"
                                )
                                for item in appointment_details
                            ]
                        )

                        action_data["awaiting_appointment_selection"] = True
                        action.action_data = action_data
                        db.commit()

                        return {
                            "reply": (
                                "That appointment ID is not in your "
                                "upcoming appointments. Please select "
                                "one of these IDs:\n\n"
                                + appointment_text
                            ),
                            "rescheduling_status": "awaiting_selection",
                            "action_id": action.id
                        }

                else:

                    appointment_details = format_patient_appointments(
                        db,
                        appointments
                    )

                    appointment_text = "\n".join(
                        [
                            (
                                f"Appointment ID: {item['appointment_id']} | "
                                f"Doctor: {item['doctor_name']} | "
                                f"Date: {item['appointment_date']} | "
                                f"Status: {item['status']}"
                            )
                            for item in appointment_details
                        ]
                    )

                    action_data["awaiting_appointment_selection"] = True
                    action.action_data = action_data
                    db.commit()

                    return {
                        "reply": (
                            "I found multiple upcoming appointments. "
                            "Please enter the appointment ID you want "
                            "to reschedule:\n\n"
                            + appointment_text
                        ),
                        "rescheduling_status": "awaiting_selection",
                        "action_id": action.id
                    }

            # ---------------------------------
            # SAVE ORIGINAL APPOINTMENT DETAILS
            # ---------------------------------

            if selected_appointment:

                doctor = db.query(
                    models.Doctor
                ).filter(
                    models.Doctor.id == selected_appointment.doctor_id
                ).first()

                if not doctor:

                    raise HTTPException(
                        status_code=404,
                        detail="The appointment's doctor could not be found."
                    )

                if not doctor.available:

                    return {
                        "reply": (
                            f"{doctor.name} is currently unavailable. "
                            "Please contact hospital staff for assistance."
                        ),
                        "rescheduling_status": "doctor_unavailable"
                    }

                action_data["appointment_id"] = selected_appointment.id

                action_data["original_doctor_id"] = (
                    selected_appointment.doctor_id
                )

                action_data["original_appointment_date"] = (
                    selected_appointment.appointment_date.isoformat()
                )

                action_data["doctor_id"] = doctor.id
                action_data["doctor_name"] = doctor.name

                action_data.pop(
                    "awaiting_appointment_selection",
                    None
                )

            action.action_data = action_data
            db.commit()

            # ---------------------------------
            # COLLECT NEW DATE AND TIME USING GROQ
            # ---------------------------------

            current_date = datetime.now(
                HOSPITAL_TIMEZONE
            ).date().isoformat()

            extracted = await extract_booking_details(
                message=message,
                current_date=current_date
            )

            if extracted.get("appointment_date"):
                action_data["appointment_date"] = (
                    extracted["appointment_date"]
                )

            if extracted.get("appointment_time"):
                action_data["appointment_time"] = (
                    extracted["appointment_time"]
                )

            action.action_data = action_data
            db.commit()

            # ---------------------------------
            # ASK FOR MISSING DATE OR TIME
            # ---------------------------------

            if not action_data.get("appointment_date"):

                return {
                    "reply": (
                        "Which date would you like to move your "
                        "appointment to?"
                    ),
                    "rescheduling_status": "collecting",
                    "action_id": action.id
                }

            if not action_data.get("appointment_time"):

                return {
                    "reply": (
                        "What time would you prefer for your "
                        "rescheduled appointment?"
                    ),
                    "rescheduling_status": "collecting",
                    "action_id": action.id
                }

            # ---------------------------------
            # VALIDATE NEW DATE AND TIME
            # ---------------------------------

            try:

                new_appointment_datetime = get_booking_datetime(
                    action_data
                )

                new_appointment_datetime = validate_appointment_slot(
                    new_appointment_datetime
                )

            except (ValueError, TypeError):

                return {
                    "reply": (
                        "I couldn't understand the new appointment "
                        "date or time. Please provide them again."
                    ),
                    "rescheduling_status": "collecting",
                    "action_id": action.id
                }

            except HTTPException as exc:

                return {
                    "reply": str(exc.detail),
                    "rescheduling_status": "collecting",
                    "action_id": action.id
                }

            # ---------------------------------
            # CHECK DOCTOR AVAILABILITY
            # EXCLUDE THE ORIGINAL APPOINTMENT
            # ---------------------------------

            doctor = db.query(
                models.Doctor
            ).filter(
                models.Doctor.id == action_data["doctor_id"]
            ).first()

            if not doctor or not doctor.available:

                return {
                    "reply": (
                        "The original doctor is currently unavailable. "
                        "Please contact hospital staff."
                    ),
                    "rescheduling_status": "doctor_unavailable",
                    "action_id": action.id
                }

            slot_available = is_booking_slot_available(
                db=db,
                doctor_id=doctor.id,
                appointment_datetime=new_appointment_datetime,
                exclude_action_id=action.id,
                exclude_appointment_id=action_data["appointment_id"]
            )

            if not slot_available:

                action.status = "collecting"
                action_data.pop("appointment_datetime", None)
                action.action_data = action_data
                db.commit()

                return {
                    "reply": (
                        f"Sorry, {doctor.name} already has an "
                        "appointment during that time. "
                        "Please provide another date or time."
                    ),
                    "rescheduling_status": "collecting",
                    "action_id": action.id
                }
            # Check whether the patient has another appointment
            # at the requested new date and time.
            patient_slot_available = is_patient_slot_available(
                db=db,
                patient_id=current_patient.id,
                appointment_datetime=new_appointment_datetime,
                exclude_action_id=action.id,
                exclude_appointment_id=action_data["appointment_id"]
            )

            if not patient_slot_available:

                action.status = "collecting"

                action_data.pop(
                    "new_appointment_datetime",
                    None
                )

                action.action_data = action_data

                db.commit()

                return {
                    "reply": (
                        "You already have another appointment "
                        "during that time. Please choose another "
                        "date or time."
                    ),
                    "rescheduling_status": "collecting",
                    "action_id": action.id
                }

            # ---------------------------------
            # SAVE RESCHEDULING CONFIRMATION
            # ---------------------------------

            action_data["new_appointment_datetime"] = (
                new_appointment_datetime.isoformat()
            )

            action.action_data = action_data
            action.status = "pending"

            action.expires_at = (
                datetime.now(HOSPITAL_TIMEZONE)
                + timedelta(minutes=5)
            )

            db.commit()
            db.refresh(action)

            # ---------------------------------
            # SHOW OLD AND NEW APPOINTMENT DETAILS
            # ---------------------------------

            patient = db.query(
                models.Patient
            ).filter(
                models.Patient.id == chat_session.patient_id
            ).first()

            old_datetime = datetime.fromisoformat(
                action_data["original_appointment_date"]
            )

            old_formatted = old_datetime.strftime(
                "%d %B %Y at %I:%M %p"
            )

            new_formatted = new_appointment_datetime.strftime(
                "%d %B %Y at %I:%M %p"
            )

            return {
                "reply": (
                    "Please review your appointment rescheduling request:\n\n"
                    f"Patient: {patient.name}\n"
                    f"Doctor: {doctor.name}\n"
                    f"Current appointment: {old_formatted}\n"
                    f"New appointment: {new_formatted}\n\n"
                    "Would you like to confirm this change? "
                    "Please use the Confirm Rescheduling option."
                ),
                "rescheduling_status": "awaiting_confirmation",
                "action_id": action.id,
                "appointment": {
                    "id": selected_appointment.id,
                    "patient_name": patient.name,
                    "doctor_name": doctor.name,
                    "old_appointment_datetime": (
                        action_data["original_appointment_date"]
                    ),
                    "new_appointment_datetime": (
                        new_appointment_datetime.isoformat()
                    ),
                    "status": selected_appointment.status
                }
            }


                # =================================
        # AI APPOINTMENT CANCELLATION
        # =================================

        cancellation_requested = is_cancellation_request(message)

        cancellation_selection_in_progress = (
            collecting_cancellation is not None
        )

        if (
            cancellation_requested
            or cancellation_selection_in_progress
        ):

            # Patient identification is required.
            if not chat_session:
                raise HTTPException(
                    status_code=401,
                    detail="Your secure AI session is not ready. Please refresh the page."
                )

            # Retrieve only this patient's active appointments.
            appointments = get_patient_active_appointments(
                db,
                chat_session.patient_id
            )

            if not appointments:

                return {
                    "reply": (
                        "You don't have any active appointments "
                        "to cancel."
                    ),
                    "cancellation_status": "no_active_appointments"
                }

            # ---------------------------------
            # PATIENT SELECTS AN APPOINTMENT
            # ---------------------------------

            selected_appointment = None

            if cancellation_selection_in_progress:

                selection = message.strip()

                if not selection.isdigit():

                    appointment_details = (
                        format_patient_appointments(
                            db,
                            appointments
                        )
                    )

                    appointment_text = "\n".join(
                        [
                            (
                                f"Appointment ID: {item['appointment_id']} | "
                                f"Doctor: {item['doctor_name']} | "
                                f"Date: {item['appointment_date']} | "
                                f"Status: {item['status']}"
                            )
                            for item in appointment_details
                        ]
                    )

                    return {
                        "reply": (
                            "Please enter the appointment ID "
                            "you want to cancel:\n\n"
                            + appointment_text
                        ),
                        "cancellation_status": "awaiting_selection"
                    }

                selected_id = int(selection)

                selected_appointment = next(
                    (
                        appointment
                        for appointment in appointments
                        if appointment.id == selected_id
                    ),
                    None
                )

                if not selected_appointment:

                    return {
                        "reply": (
                            "That appointment ID is not in your "
                            "active appointments. Please enter "
                            "one of the IDs shown in the list."
                        ),
                        "cancellation_status": "awaiting_selection"
                    }

                action = collecting_cancellation

            # ---------------------------------
            # FIRST CANCELLATION REQUEST
            # ---------------------------------

            else:

                if len(appointments) > 1:

                    appointment_details = (
                        format_patient_appointments(
                            db,
                            appointments
                        )
                    )

                    appointment_text = "\n".join(
                        [
                            (
                                f"Appointment ID: {item['appointment_id']} | "
                                f"Doctor: {item['doctor_name']} | "
                                f"Date: {item['appointment_date']} | "
                                f"Status: {item['status']}"
                            )
                            for item in appointment_details
                        ]
                    )

                    action = models.PendingAIAction(
                        session_id=session_id,
                        patient_id=chat_session.patient_id,
                        action_type="cancellation",
                        action_data={},
                        status="collecting",
                        expires_at=(
                            datetime.now(HOSPITAL_TIMEZONE)
                            + timedelta(minutes=15)
                        )
                    )

                    db.add(action)
                    db.commit()

                    return {
                        "reply": (
                            "I found multiple active appointments. "
                            "Please enter the appointment ID you "
                            "want to cancel:\n\n"
                            + appointment_text
                        ),
                        "cancellation_status": "awaiting_selection"
                    }

                selected_appointment = appointments[0]

                action = models.PendingAIAction(
                    session_id=session_id,
                    patient_id=chat_session.patient_id,
                    action_type="cancellation",
                    action_data={},
                    status="pending",
                    expires_at=(
                        datetime.now(HOSPITAL_TIMEZONE)
                        + timedelta(minutes=5)
                    )
                )

                db.add(action)

            # ---------------------------------
            # PREPARE CANCELLATION CONFIRMATION
            # ---------------------------------

            doctor = db.query(
                models.Doctor
            ).filter(
                models.Doctor.id == selected_appointment.doctor_id
            ).first()

            action.action_data = {
                "appointment_id": selected_appointment.id,
                "original_doctor_id": selected_appointment.doctor_id,
                "original_appointment_date": (
                    selected_appointment.appointment_date.isoformat()
                )
            }

            action.status = "pending"

            action.expires_at = (
                datetime.now(HOSPITAL_TIMEZONE)
                + timedelta(minutes=5)
            )

            db.commit()
            db.refresh(action)

            formatted_datetime = (
                selected_appointment.appointment_date.strftime(
                    "%d %B %Y at %I:%M %p"
                )
            )

            return {
                "reply": (
                    "Please review the appointment you want to cancel:\n\n"
                    f"Appointment ID: {selected_appointment.id}\n"
                    f"Doctor: {doctor.name if doctor else 'Unknown doctor'}\n"
                    f"Appointment: {formatted_datetime}\n"
                    f"Status: {selected_appointment.status}\n\n"
                    "Are you sure you want to cancel this appointment? "
                    "Please use the Confirm Cancellation option."
                ),
                "cancellation_status": "awaiting_confirmation",
                "action_id": action.id,
                "appointment": {
                    "id": selected_appointment.id,
                    "doctor_name": (
                        doctor.name if doctor else "Unknown doctor"
                    ),
                    "appointment_date": (
                        selected_appointment.appointment_date.isoformat()
                    ),
                    "status": selected_appointment.status
                }
            }

        # =================================
        # 2. DETECT BOOKING REQUEST
        # =================================

        booking_in_progress = (
            collecting_action is not None
        )

        booking_requested = (
            is_booking_request(message)
            or booking_in_progress
        )

        if booking_requested:

            # Patient identification is required.
            if not chat_session:
                raise HTTPException(
                    status_code=401,
                    detail="Your secure AI session is not ready. Please refresh the page."
                )

            # =================================
            # 3. EXTRACT BOOKING DETAILS USING GROQ
            # =================================

            current_date = datetime.now(
                HOSPITAL_TIMEZONE
            ).date().isoformat()

            extracted = await extract_booking_details(
                message=message,
                current_date=current_date
            )

            # =================================
            # 4. CREATE OR UPDATE COLLECTING ACTION
            # =================================

            if collecting_action:

                action = collecting_action

                action_data = dict(
    collecting_action.action_data or {}
)

            else:

                action_data = {}

                action = models.PendingAIAction(
                    session_id=session_id,
                    patient_id=chat_session.patient_id,
                    action_type="booking",
                    action_data={},
                    status="collecting",
                    expires_at=(
                        datetime.now(HOSPITAL_TIMEZONE)
                        + timedelta(minutes=30)
                    )
                )

                db.add(action)

            # Update only fields actually extracted.
            if extracted.get("doctor_name"):

                action_data["doctor_name"] = (
                    extracted["doctor_name"]
                )

            if extracted.get("appointment_date"):

                action_data["appointment_date"] = (
                    extracted["appointment_date"]
                )

            if extracted.get("appointment_time"):

                action_data["appointment_time"] = (
                    extracted["appointment_time"]
                )

            action.action_data = action_data

            db.commit()
            db.refresh(action)

            # =================================
            # 5. ASK FOR MISSING DETAILS
            # =================================

            missing_prompt = get_booking_prompt(
                action_data
            )

            if missing_prompt:

                return {
                    "reply": missing_prompt,
                    "booking_status": "collecting",
                    "action_id": action.id
                }

            # =================================
            # 6. MATCH DOCTOR
            # =================================

            doctor = find_booking_doctor(
                db,
                action_data["doctor_name"]
            )

            if not doctor:

                return {
                    "reply": (
                        "I couldn't uniquely identify that doctor "
                        "in our hospital records. Please provide "
                        "the doctor's full registered name."
                    ),
                    "booking_status": "collecting",
                    "action_id": action.id
                }

            if not doctor.available:

                return {
                    "reply": (
                        f"{doctor.name} is currently unavailable. "
                        "Please choose another doctor."
                    ),
                    "booking_status": "collecting",
                    "action_id": action.id
                }

            # =================================
            # 7. VALIDATE DATE AND TIME
            # =================================

            try:

                appointment_datetime = get_booking_datetime(
                    action_data
                )

                appointment_datetime = validate_appointment_slot(
                    appointment_datetime
                )

            except (ValueError, TypeError):

                return {
                    "reply": (
                        "I couldn't understand the appointment "
                        "date or time. Please provide them again."
                    ),
                    "booking_status": "collecting",
                    "action_id": action.id
                }

            except HTTPException as exc:

                return {
                    "reply": str(exc.detail),
                    "booking_status": "collecting",
                    "action_id": action.id
                }

            # =================================
            # 8. CHECK SLOT AVAILABILITY
            # =================================

            # First check whether the doctor is available.
            slot_available = is_booking_slot_available(
                db=db,
                doctor_id=doctor.id,
                appointment_datetime=appointment_datetime,
                exclude_action_id=action.id
            )

            if not slot_available:

                return {
                    "reply": (
                        f"Sorry, {doctor.name} already has an "
                        "appointment during that time. "
                        "Please provide another appointment time."
                    ),
                    "booking_status": "collecting",
                    "action_id": action.id
                }


            # Next check whether the patient has another appointment.
            patient_slot_available = is_patient_slot_available(
                db=db,
                patient_id=chat_session.patient_id,
                appointment_datetime=appointment_datetime,
                exclude_action_id=action.id
            )

            if not patient_slot_available:

                return {
                    "reply": (
                        "You already have another appointment "
                        "during that time. Please choose another "
                        "date or time."
                    ),
                    "booking_status": "collecting",
                    "action_id": action.id
                }
            # =================================
            # 9. SAVE PENDING CONFIRMATION
            # =================================

            action_data["doctor_id"] = doctor.id

            action_data["doctor_name"] = doctor.name

            action_data["appointment_datetime"] = (
                appointment_datetime.isoformat()
            )

            action.action_data = action_data

            action.status = "pending"

            action.expires_at = (
                datetime.now(HOSPITAL_TIMEZONE)
                + timedelta(minutes=5)
            )

            db.commit()

            # =================================
            # 10. SHOW BOOKING SUMMARY
            # =================================

            patient = db.query(
                models.Patient
            ).filter(
                models.Patient.id == chat_session.patient_id
            ).first()

            formatted_datetime = appointment_datetime.strftime(
                "%d %B %Y at %I:%M %p"
            )

            return {
                "reply": (
                    "Please review your appointment details:\n\n"
                    f"Patient: {patient.name}\n"
                    f"Doctor: {doctor.name}\n"
                    f"Specialization: {doctor.specialization}\n"
                    f"Appointment: {formatted_datetime}\n\n"
                    "Would you like to confirm this appointment? "
                    "Please use the Confirm Booking option."
                ),
                "booking_status": "awaiting_confirmation",
                "action_id": action.id,
                "appointment": {
                    "patient_name": patient.name,
                    "doctor_name": doctor.name,
                    "specialization": doctor.specialization,
                    "appointment_datetime": (
                        appointment_datetime.isoformat()
                    )
                }
            }

        # =================================
        # 11. NORMAL HEALTHCARE CHAT
        # =================================

        services = db.query(
            models.HealthcareService
        ).all()

        healthcare_services = [
            {
                "name": service.name,
                "department": service.department,
                "description": service.description,
                "available": service.available
            }
            for service in services
        ]

        doctors = db.query(
            models.Doctor
        ).all()

        doctor_data = [
            {
                "id": doctor.id,
                "name": doctor.name,
                "specialization": doctor.specialization,
                "available": doctor.available
            }
            for doctor in doctors
        ]

        availability_keywords = [
            "available",
            "availability",
            "free slot",
            "free slots",
            "appointment slot",
            "appointment slots",
            "slots",
            "schedule"
        ]

        is_availability_question = any(
            keyword in message.lower()
            for keyword in availability_keywords
        )

        doctor_slots = []

        if is_availability_question:

            appointment_day = extract_requested_date(
                message
            )

            matching_doctors = find_matching_doctors(
                message,
                doctors
            )

            all_doctors_phrases = [
                "which doctors",
                "available doctors",
                "doctors available",
                "any doctor",
                "who is available",
                "who are available"
            ]

            if (
                not matching_doctors
                and any(
                    phrase in message.lower()
                    for phrase in all_doctors_phrases
                )
            ):

                matching_doctors = doctors

            if appointment_day and matching_doctors:

                for doctor in matching_doctors:

                    slot_information = retrieve_doctor_slots(
                        doctor=doctor,
                        appointment_day=appointment_day,
                        db=db
                    )

                    doctor_slots.append(
                        slot_information
                    )

            elif appointment_day and not matching_doctors:

                doctor_slots = [{
                    "status": "no_matching_doctor",
                    "message": (
                        "No matching doctor was identified "
                        "in the hospital records."
                    )
                }]

        agent_result = await generate_agent_response(
            message=message,
            healthcare_services=healthcare_services,
            doctors=doctor_data,
            doctor_slots=doctor_slots
        )

        return {
            "reply": agent_result["reply"],
            "sources": agent_result.get("sources", []),
            "used_rag": agent_result.get("used_rag", False)
        }

    except HTTPException:
        raise

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception:

        logger.exception(
            "AI chat request failed"
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "AI service or hospital information "
                "is temporarily unavailable."
            )
        )


# =================================
# CONFIRM AI BOOKING API
# =================================

@app.post("/ai/confirm-booking")
def confirm_ai_booking(
    request: AIConfirmBookingRequest,
    current_patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db)
):

    # =================================
    # 1. VERIFY PATIENT SESSION
    # =================================

    chat_session = get_active_chat_session(
        db,
        request.session_id
    )
    
    if not chat_session:

        raise HTTPException(
            status_code=401,
            detail="Your chat session has expired. Please identify yourself again."
        )
    if chat_session.patient_id != current_patient.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot confirm another patient's booking."
        )
    
    # =================================
    # 2. FIND THE PENDING BOOKING
    # =================================

    action = db.query(
        models.PendingAIAction
    ).filter(
        models.PendingAIAction.id == request.action_id,
        models.PendingAIAction.session_id == request.session_id,
        models.PendingAIAction.patient_id == chat_session.patient_id,
        models.PendingAIAction.action_type == "booking"
    ).first()

    if not action:

        raise HTTPException(
            status_code=404,
            detail="Booking request not found."
        )

    if action.status != "pending":

        raise HTTPException(
            status_code=400,
            detail="This booking request is no longer awaiting confirmation."
        )

    # =================================
    # 3. CHECK CONFIRMATION EXPIRY
    # =================================

    now = datetime.now(HOSPITAL_TIMEZONE)

    expiry = action.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(
            tzinfo=HOSPITAL_TIMEZONE
        )

    if expiry <= now:

        action.status = "expired"

        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Your booking confirmation has expired. Please start again."
        )

    # =================================
    # 4. RETRIEVE BOOKING DETAILS
    # =================================

    action_data = action.action_data or {}

    doctor = db.query(
        models.Doctor
    ).filter(
        models.Doctor.id == action_data.get("doctor_id")
    ).first()

    if not doctor or not doctor.available:

        raise HTTPException(
            status_code=400,
            detail="The selected doctor is currently unavailable."
        )

    try:

        appointment_datetime = datetime.fromisoformat(
            action_data["appointment_datetime"]
        )

        appointment_datetime = validate_appointment_slot(
            appointment_datetime
        )

    except (KeyError, ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="The saved appointment details are invalid."
        )

    # =================================
    # 5. RECHECK SLOT AVAILABILITY
    # =================================

    slot_available = is_booking_slot_available(
        db=db,
        doctor_id=doctor.id,
        appointment_datetime=appointment_datetime,
        exclude_action_id=action.id
    )

    if not slot_available:

        action.status = "cancelled"

        db.commit()

        raise HTTPException(
            status_code=409,
            detail=(
                "Sorry, this appointment slot is no longer "
                "available. Please start a new booking."
            )
        )
    
    # Check patient's other appointments
    patient_slot_available = is_patient_slot_available(
        db=db,
        patient_id=chat_session.patient_id,
        appointment_datetime=appointment_datetime,
        exclude_action_id=action.id
    )

    if not patient_slot_available:
        action.status = "cancelled"
        db.commit()

        raise HTTPException(
            status_code=409,
            detail=(
                "You already have another appointment "
                "during this time. Please select another slot."
            )
        )
    # =================================
    # 6. CREATE APPOINTMENT
    # =================================

    appointment = models.Appointment(
        patient_id=chat_session.patient_id,
        doctor_id=doctor.id,
        appointment_date=appointment_datetime,
        status="pending"
    )

    db.add(appointment)

    # Mark the AI action as completed.
    action.status = "confirmed"

    try:

        db.commit()

        db.refresh(appointment)

    except Exception:

        db.rollback()

        logger.exception(
            "AI appointment booking failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to complete the appointment booking."
        )

    # =================================
    # 7. RETURN CONFIRMED RESULT
    # =================================

    return {
        "success": True,
        "message": "Your appointment has been booked successfully.",
        "appointment": {
            "id": appointment.id,
            "patient_id": appointment.patient_id,
            "doctor_id": appointment.doctor_id,
            "doctor_name": doctor.name,
            "appointment_date": (
                appointment.appointment_date.isoformat()
            ),
            "status": appointment.status
        }
    }



# =================================
# CONFIRM AI APPOINTMENT ACTION API
# Supports cancellation and rescheduling
# =================================

@app.post("/ai/confirm-action")
def confirm_ai_action(
    request: AIConfirmActionRequest,
    current_patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db)
):

    # =================================
    # 1. VERIFY PATIENT SESSION
    # =================================

    chat_session = get_active_chat_session(
        db,
        request.session_id
    )

    if not chat_session:
        raise HTTPException(
            status_code=401,
            detail="Your chat session has expired. Please identify yourself again."
        )
    if chat_session.patient_id != current_patient.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot confirm another patient's appointment action."
        )
    
    # =================================
    # 2. FIND PENDING ACTION
    # =================================

    action = db.query(
        models.PendingAIAction
    ).filter(
        models.PendingAIAction.id == request.action_id,
        models.PendingAIAction.session_id == request.session_id,
        models.PendingAIAction.patient_id == chat_session.patient_id,
        models.PendingAIAction.action_type.in_([
            "cancellation",
            "rescheduling"
        ])
    ).first()

    if not action:
        raise HTTPException(
            status_code=404,
            detail="Appointment action not found."
        )

    if action.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="This appointment action is no longer awaiting confirmation."
        )

    # =================================
    # 3. CHECK CONFIRMATION EXPIRY
    # =================================

    now = datetime.now(HOSPITAL_TIMEZONE)

    expiry = action.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(
            tzinfo=HOSPITAL_TIMEZONE
        )

    if expiry <= now:

        action.status = "expired"
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Your confirmation has expired. Please start again."
        )

    action_data = action.action_data or {}

    # =================================
    # 4. FIND ORIGINAL APPOINTMENT
    # =================================

    appointment = db.query(
        models.Appointment
    ).filter(
        models.Appointment.id == action_data.get("appointment_id"),
        models.Appointment.patient_id == chat_session.patient_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="The appointment could not be found."
        )

    if appointment.status not in ACTIVE_APPOINTMENT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="This appointment is no longer active."
        )

    # =================================
    # 5. VERIFY ORIGINAL APPOINTMENT DETAILS
    # =================================

    original_date = action_data.get(
        "original_appointment_date"
    )

    original_doctor_id = action_data.get(
        "original_doctor_id"
    )

    if not original_date or original_doctor_id is None:
        raise HTTPException(
            status_code=400,
            detail="The saved appointment details are incomplete."
        )

    try:

        saved_original_date = normalize_appointment_datetime(
            datetime.fromisoformat(original_date)
        )

        current_original_date = normalize_appointment_datetime(
            appointment.appointment_date
        )

    except (ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="The saved appointment date is invalid."
        )

    if (
        appointment.doctor_id != original_doctor_id
        or current_original_date != saved_original_date
    ):
        raise HTTPException(
            status_code=409,
            detail="The appointment details have changed. Please start again."
        )

    # =================================
    # 6. HANDLE CANCELLATION
    # =================================

    if action.action_type == "cancellation":

        appointment.status = "cancelled"
        action.status = "confirmed"

        try:

            db.commit()
            db.refresh(appointment)

        except Exception:

            db.rollback()

            logger.exception(
                "AI appointment cancellation failed"
            )

            raise HTTPException(
                status_code=500,
                detail="Unable to cancel the appointment."
            )

        doctor = db.query(
            models.Doctor
        ).filter(
            models.Doctor.id == appointment.doctor_id
        ).first()

        return {
            "success": True,
            "message": "Your appointment has been cancelled successfully.",
            "appointment": {
                "id": appointment.id,
                "patient_id": appointment.patient_id,
                "doctor_id": appointment.doctor_id,
                "doctor_name": doctor.name if doctor else "Unknown doctor",
                "appointment_date": appointment.appointment_date.isoformat(),
                "status": appointment.status
            }
        }


    # =================================
    # 7. HANDLE RESCHEDULING
    # =================================

    if action.action_type == "rescheduling":

        doctor = db.query(
            models.Doctor
        ).filter(
            models.Doctor.id == appointment.doctor_id
        ).first()

        if not doctor or not doctor.available:

            raise HTTPException(
                status_code=400,
                detail="The doctor is currently unavailable."
            )

        # Retrieve the requested new appointment date.
        try:

            new_appointment_datetime = datetime.fromisoformat(
                action_data["new_appointment_datetime"]
            )

            new_appointment_datetime = validate_appointment_slot(
                new_appointment_datetime
            )

        except (KeyError, ValueError, TypeError):

            raise HTTPException(
                status_code=400,
                detail="The new appointment details are invalid."
            )

        except HTTPException:
            raise

        # Recheck doctor availability.
        slot_available = is_booking_slot_available(
            db=db,
            doctor_id=doctor.id,
            appointment_datetime=new_appointment_datetime,
            exclude_action_id=action.id,
            exclude_appointment_id=appointment.id
        )

        if not slot_available:

            action.status = "cancelled"
            db.commit()

            raise HTTPException(
                status_code=409,
                detail=(
                    "Sorry, this slot is no longer available. "
                    "Please start a new rescheduling request."
                )
            )

        # Recheck patient availability.
        # Exclude the original appointment because it is
        # being moved to the new date and time.
        patient_slot_available = is_patient_slot_available(
            db=db,
            patient_id=chat_session.patient_id,
            appointment_datetime=new_appointment_datetime,
            exclude_action_id=action.id,
            exclude_appointment_id=appointment.id
        )

        if not patient_slot_available:

            action.status = "cancelled"
            db.commit()

            raise HTTPException(
                status_code=409,
                detail=(
                    "You already have another appointment "
                    "during this time. Please start a new "
                    "rescheduling request."
                )
            )

        # Update the EXISTING appointment.
        # Do not create a new appointment.
        appointment.appointment_date = new_appointment_datetime

        action.status = "confirmed"

        try:

            db.commit()
            db.refresh(appointment)

        except Exception:

            db.rollback()

            logger.exception(
                "AI appointment rescheduling failed"
            )

            raise HTTPException(
                status_code=500,
                detail="Unable to reschedule the appointment."
            )

        return {
            "success": True,
            "message": "Your appointment has been rescheduled successfully.",
            "appointment": {
                "id": appointment.id,
                "patient_id": appointment.patient_id,
                "doctor_id": appointment.doctor_id,
                "doctor_name": doctor.name,
                "old_appointment_date": original_date,
                "appointment_date": appointment.appointment_date.isoformat(),
                "status": appointment.status
            }
        }

    raise HTTPException(
        status_code=400,
        detail="Unsupported appointment action."
    )

@app.post("/ai/identify-patient")
def identify_ai_patient(
    request: AIIdentifyPatientRequest,
    current_patient: models.Patient = Depends(get_current_patient),
    db: Session = Depends(get_db)
):
    # The JWT determines which patient is logged in.
    patient_id = current_patient.id

    existing_session = db.query(
        models.AIChatSession
    ).filter(
        models.AIChatSession.session_id == request.session_id
    ).first()

    if existing_session:
        # A chat session must never be reassigned to another patient.
        if existing_session.patient_id != patient_id:
            raise HTTPException(
                status_code=403,
                detail="This chat session belongs to another patient."
            )

        existing_session.expires_at = (
            datetime.now(HOSPITAL_TIMEZONE) + timedelta(hours=24)
        )

        db.commit()

        return {
            "success": True,
            "message": "Patient session is ready."
        }

    new_session = models.AIChatSession(
        session_id=request.session_id,
        patient_id=patient_id,
        expires_at=(
            datetime.now(HOSPITAL_TIMEZONE) + timedelta(hours=24)
        )
    )

    db.add(new_session)
    db.commit()

    return {
        "success": True,
        "message": "Patient session initialized successfully."
    }
