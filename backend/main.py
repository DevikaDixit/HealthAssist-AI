
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from schemas import (
    PatientCreate, PatientUpdate, PatientResponse,
    DoctorCreate, DoctorUpdate, DoctorResponse,
    AppointmentCreate, AppointmentUpdate, AppointmentResponse,
    StaffRequestCreate, StaffRequestUpdate, StaffRequestResponse
)

import models
from database import engine, get_db


# Create database tables
models.Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="HealthAssist AI",
    description="Healthcare Appointment and Patient Assistance Platform",
    version="1.0.0"
)


# React frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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

# 1. Create Patient
@app.post("/patients/", response_model=PatientResponse)
def create_patient(
    patient: PatientCreate,
    db: Session = Depends(get_db)
):
    existing_patient = db.query(models.Patient).filter(
        models.Patient.email == patient.email
    ).first()

    if existing_patient:
        raise HTTPException(
            status_code=400,
            detail="Patient with this email already exists"
        )

    new_patient = models.Patient(
        name=patient.name,
        email=patient.email,
        phone=patient.phone
    )

    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    return new_patient


# 2. Get All Patients
@app.get("/patients/", response_model=list[PatientResponse])
def get_patients(db: Session = Depends(get_db)):
    return db.query(models.Patient).all()


# 3. Get Patient By ID
@app.get("/patients/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db)
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    return patient


# 4. Update Patient
@app.put("/patients/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db)
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    existing_email = db.query(models.Patient).filter(
        models.Patient.email == patient_data.email,
        models.Patient.id != patient_id
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=400,
            detail="Email already belongs to another patient"
        )

    patient.name = patient_data.name
    patient.email = patient_data.email
    patient.phone = patient_data.phone

    db.commit()
    db.refresh(patient)

    return patient


# 5. Delete Patient
@app.delete("/patients/{patient_id}")
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db)
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    db.delete(patient)
    db.commit()

    return {"message": "Patient deleted successfully"}


# =================================
# DOCTOR CRUD APIs
# =================================

# 1. Create Doctor
@app.post("/doctors/", response_model=DoctorResponse)
def create_doctor(
    doctor: DoctorCreate,
    db: Session = Depends(get_db)
):
    new_doctor = models.Doctor(
        name=doctor.name,
        specialization=doctor.specialization,
        available=True
    )

    db.add(new_doctor)
    db.commit()
    db.refresh(new_doctor)

    return new_doctor


# 2. Get All Doctors
@app.get("/doctors/", response_model=list[DoctorResponse])
def get_doctors(db: Session = Depends(get_db)):
    return db.query(models.Doctor).all()


# 3. Get Doctor By ID
@app.get("/doctors/{doctor_id}", response_model=DoctorResponse)
def get_doctor(
    doctor_id: int,
    db: Session = Depends(get_db)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    return doctor


# =================================
# DOCTOR AVAILABILITY CHECK API
# =================================

@app.get("/doctors/{doctor_id}/availability")
def check_doctor_availability(
    doctor_id: int,
    appointment_date: datetime,
    db: Session = Depends(get_db)
):
    # Check whether doctor exists
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Check doctor's general availability
    if not doctor.available:
        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "appointment_date": appointment_date,
            "available": False,
            "message": "Doctor is currently unavailable"
        }

    # Check existing appointments at the requested time
    existing_appointment = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor_id,
        models.Appointment.appointment_date == appointment_date,
        models.Appointment.status.in_(["pending", "confirmed"])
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


# 4. Update Doctor
@app.put("/doctors/{doctor_id}", response_model=DoctorResponse)
def update_doctor(
    doctor_id: int,
    doctor_data: DoctorUpdate,
    db: Session = Depends(get_db)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    doctor.name = doctor_data.name
    doctor.specialization = doctor_data.specialization
    doctor.available = doctor_data.available

    db.commit()
    db.refresh(doctor)

    return doctor


# 5. Delete Doctor
@app.delete("/doctors/{doctor_id}")
def delete_doctor(
    doctor_id: int,
    db: Session = Depends(get_db)
):
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    db.delete(doctor)
    db.commit()

    return {"message": "Doctor deleted successfully"}


# =================================
# APPOINTMENT CRUD APIs
# =================================

# 1. Create Appointment
@app.post("/appointments/", response_model=AppointmentResponse)
def create_appointment(
    appointment: AppointmentCreate,
    db: Session = Depends(get_db)
):
    # Check whether patient exists
    patient = db.query(models.Patient).filter(
        models.Patient.id == appointment.patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Check whether doctor exists
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == appointment.doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Check doctor's general availability
    if not doctor.available:
        raise HTTPException(
            status_code=400,
            detail="Doctor is currently unavailable"
        )

    # Check whether requested time is already booked
    existing_appointment = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == appointment.doctor_id,
        models.Appointment.appointment_date == appointment.appointment_date,
        models.Appointment.status.in_(["pending", "confirmed"])
    ).first()

    if existing_appointment:
        raise HTTPException(
            status_code=400,
            detail="This doctor already has an appointment at this time"
        )

    new_appointment = models.Appointment(
        patient_id=appointment.patient_id,
        doctor_id=appointment.doctor_id,
        appointment_date=appointment.appointment_date,
        status="pending"
    )

    db.add(new_appointment)
    db.commit()
    db.refresh(new_appointment)

    return new_appointment


# 2. Get All Appointments
@app.get("/appointments/", response_model=list[AppointmentResponse])
def get_appointments(db: Session = Depends(get_db)):
    return db.query(models.Appointment).all()


# 3. Get Appointment By ID
@app.get(
    "/appointments/{appointment_id}",
    response_model=AppointmentResponse
)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_db)
):
    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    return appointment


# 4. Update Appointment
@app.put(
    "/appointments/{appointment_id}",
    response_model=AppointmentResponse
)
def update_appointment(
    appointment_id: int,
    appointment_data: AppointmentUpdate,
    db: Session = Depends(get_db)
):
    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # Validate patient
    patient = db.query(models.Patient).filter(
        models.Patient.id == appointment_data.patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Validate doctor
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == appointment_data.doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Check doctor's general availability
    if not doctor.available:
        raise HTTPException(
            status_code=400,
            detail="Doctor is currently unavailable"
        )

    # Check whether another appointment occupies this time
    existing_appointment = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == appointment_data.doctor_id,
        models.Appointment.appointment_date == appointment_data.appointment_date,
        models.Appointment.status.in_(["pending", "confirmed"]),
        models.Appointment.id != appointment_id
    ).first()

    if existing_appointment:
        raise HTTPException(
            status_code=400,
            detail="This doctor already has an appointment at this time"
        )

    appointment.patient_id = appointment_data.patient_id
    appointment.doctor_id = appointment_data.doctor_id
    appointment.appointment_date = appointment_data.appointment_date
    appointment.status = appointment_data.status

    db.commit()
    db.refresh(appointment)

    return appointment


# 5. Delete Appointment
@app.delete("/appointments/{appointment_id}")
def delete_appointment(
    appointment_id: int,
    db: Session = Depends(get_db)
):
    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    db.delete(appointment)
    db.commit()

    return {"message": "Appointment deleted successfully"}


# =================================
# STAFF REQUEST CRUD APIs
# =================================

# 1. Create Staff Request
@app.post("/staff-requests/", response_model=StaffRequestResponse)
def create_staff_request(
    request: StaffRequestCreate,
    db: Session = Depends(get_db)
):
    if request.patient_id is not None:
        patient = db.query(models.Patient).filter(
            models.Patient.id == request.patient_id
        ).first()

        if not patient:
            raise HTTPException(
                status_code=404,
                detail="Patient not found"
            )

    new_request = models.StaffRequest(
        patient_id=request.patient_id,
        query=request.query,
        status="pending"
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return new_request


# 2. Get All Staff Requests
@app.get(
    "/staff-requests/",
    response_model=list[StaffRequestResponse]
)
def get_staff_requests(db: Session = Depends(get_db)):
    return db.query(models.StaffRequest).all()


# 3. Get Staff Request By ID
@app.get(
    "/staff-requests/{request_id}",
    response_model=StaffRequestResponse
)
def get_staff_request(
    request_id: int,
    db: Session = Depends(get_db)
):
    request = db.query(models.StaffRequest).filter(
        models.StaffRequest.id == request_id
    ).first()

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Staff request not found"
        )

    return request


# 4. Update Staff Request
@app.put(
    "/staff-requests/{request_id}",
    response_model=StaffRequestResponse
)
def update_staff_request(
    request_id: int,
    request_data: StaffRequestUpdate,
    db: Session = Depends(get_db)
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
    db: Session = Depends(get_db)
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
