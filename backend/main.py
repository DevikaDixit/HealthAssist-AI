
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from schemas import (
    PatientCreate, PatientUpdate, PatientResponse,
    DoctorCreate, DoctorUpdate, DoctorResponse,
    AppointmentCreate, AppointmentUpdate, AppointmentResponse,
    StaffRequestCreate, StaffRequestUpdate, StaffRequestResponse,
    HealthcareServiceCreate, HealthcareServiceUpdate,
    HealthcareServiceResponse
)

import models
from database import engine, get_db


# =================================
# CREATE DATABASE TABLES
# =================================

models.Base.metadata.create_all(bind=engine)


# =================================
# FASTAPI APPLICATION
# =================================

app = FastAPI(
    title="HealthAssist AI",
    description="Healthcare Appointment and Patient Assistance Platform",
    version="1.0.0"
)


# =================================
# CORS CONFIGURATION
# =================================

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


@app.get("/patients/", response_model=list[PatientResponse])
def get_patients(db: Session = Depends(get_db)):
    return db.query(models.Patient).all()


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


@app.get("/doctors/", response_model=list[DoctorResponse])
def get_doctors(db: Session = Depends(get_db)):
    return db.query(models.Doctor).all()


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


@app.get("/doctors/{doctor_id}/availability")
def check_doctor_availability(
    doctor_id: int,
    appointment_date: datetime,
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

    if not doctor.available:
        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "appointment_date": appointment_date,
            "available": False,
            "message": "Doctor is currently unavailable"
        }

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

@app.post("/appointments/", response_model=AppointmentResponse)
def create_appointment(
    appointment: AppointmentCreate,
    db: Session = Depends(get_db)
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == appointment.patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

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


@app.get("/appointments/", response_model=list[AppointmentResponse])
def get_appointments(db: Session = Depends(get_db)):
    return db.query(models.Appointment).all()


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

    patient = db.query(models.Patient).filter(
        models.Patient.id == appointment_data.patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == appointment_data.doctor_id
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
# STAFF ESCALATION
# =================================

# AUTOMATIC DEPARTMENT ROUTING

def assign_department(query: str):
    query_text = query.lower()

    routing_rules = {
        "Reception": [
            "appointment", "booking", "reschedule",
            "cancel appointment", "doctor availability",
            "appointment time"
        ],

        "Billing": [
            "bill", "billing", "payment", "refund",
            "invoice", "charge", "fee"
        ],

        "Medical Records": [
            "medical report", "test report",
            "lab report", "medical records",
            "prescription copy"
        ],

        "Medical Staff": [
            "medical advice", "symptoms",
            "medicine", "medication", "treatment",
            "side effects", "health problem"
        ],

        "Administration": [
            "update details", "change phone",
            "change email", "correct name",
            "patient information", "personal details"
        ]
    }

    for department, keywords in routing_rules.items():
        if any(keyword in query_text for keyword in keywords):
            return department

    return "General Support"


# 1. CREATE STAFF REQUEST

@app.post(
    "/staff-requests/",
    response_model=StaffRequestResponse
)
def create_staff_request(
    request: StaffRequestCreate,
    db: Session = Depends(get_db)
):
    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    if request.patient_id is not None:
        patient = db.query(models.Patient).filter(
            models.Patient.id == request.patient_id
        ).first()

        if not patient:
            raise HTTPException(
                status_code=404,
                detail="Patient not found"
            )

    department = assign_department(request.query)

    new_request = models.StaffRequest(
        patient_id=request.patient_id,
        query=request.query.strip(),
        department=department,
        status="pending"
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return new_request


# 2. GET ALL STAFF REQUESTS

@app.get(
    "/staff-requests/",
    response_model=list[StaffRequestResponse]
)
def get_staff_requests(db: Session = Depends(get_db)):
    return db.query(models.StaffRequest).order_by(
        models.StaffRequest.created_at.desc()
    ).all()


# 3. GET INDIVIDUAL STAFF REQUEST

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


# 4. GET PENDING REQUESTS

@app.get(
    "/staff-requests/status/pending",
    response_model=list[StaffRequestResponse]
)
def get_pending_requests(db: Session = Depends(get_db)):
    return db.query(models.StaffRequest).filter(
        models.StaffRequest.status == "pending"
    ).order_by(
        models.StaffRequest.created_at.desc()
    ).all()


# 5. GET RESOLVED REQUESTS

@app.get(
    "/staff-requests/status/resolved",
    response_model=list[StaffRequestResponse]
)
def get_resolved_requests(db: Session = Depends(get_db)):
    return db.query(models.StaffRequest).filter(
        models.StaffRequest.status == "resolved"
    ).order_by(
        models.StaffRequest.created_at.desc()
    ).all()


# 6. UPDATE STAFF REQUEST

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

    if request_data.query is not None:
        if not request_data.query.strip():
            raise HTTPException(
                status_code=400,
                detail="Query cannot be empty"
            )

        request.query = request_data.query.strip()
        request.department = assign_department(request.query)

    if request_data.status is not None:
        if request_data.status not in ["pending", "resolved"]:
            raise HTTPException(
                status_code=400,
                detail="Status must be pending or resolved"
            )

        request.status = request_data.status

    if request_data.resolution_note is not None:
        if request.status != "resolved":
            raise HTTPException(
                status_code=400,
                detail="Resolve the request before adding a resolution note"
            )

        request.resolution_note = request_data.resolution_note

    db.commit()
    db.refresh(request)

    return request


# 7. RESOLVE STAFF REQUEST

@app.patch(
    "/staff-requests/{request_id}/resolve",
    response_model=StaffRequestResponse
)
def resolve_staff_request(
    request_id: int,
    resolution_note: str,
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

    if request.status == "resolved":
        raise HTTPException(
            status_code=400,
            detail="Request is already resolved"
        )

    if not resolution_note.strip():
        raise HTTPException(
            status_code=400,
            detail="Resolution note cannot be empty"
        )

    request.status = "resolved"
    request.resolution_note = resolution_note.strip()

    db.commit()
    db.refresh(request)

    return request


# 8. DELETE STAFF REQUEST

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


# =================================
# HEALTHCARE SERVICE CRUD APIs
# =================================

@app.post("/services/", response_model=HealthcareServiceResponse)
def create_healthcare_service(
    service: HealthcareServiceCreate,
    db: Session = Depends(get_db)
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


@app.get("/services/", response_model=list[HealthcareServiceResponse])
def get_healthcare_services(db: Session = Depends(get_db)):
    return db.query(models.HealthcareService).all()


@app.get("/services/{service_id}", response_model=HealthcareServiceResponse)
def get_healthcare_service(
    service_id: int,
    db: Session = Depends(get_db)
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


@app.put("/services/{service_id}", response_model=HealthcareServiceResponse)
def update_healthcare_service(
    service_id: int,
    service_data: HealthcareServiceUpdate,
    db: Session = Depends(get_db)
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


@app.delete("/services/{service_id}")
def delete_healthcare_service(
    service_id: int,
    db: Session = Depends(get_db)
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
