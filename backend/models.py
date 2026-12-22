
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON
)
from sqlalchemy.sql import func

from database import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone = Column(String(20))


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    specialization = Column(String(100))
    available = Column(Boolean, default=True)


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    appointment_date = Column(DateTime, nullable=False)
    status = Column(String(30), default="pending")


class StaffRequest(Base):
    __tablename__ = "staff_requests"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=True)
    query = Column(Text, nullable=False)
    department = Column(String(100), nullable=False, default="General Support")
    status = Column(String(30), default="pending")
    resolution_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class HealthcareService(Base):
    __tablename__ = "healthcare_services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    available = Column(Boolean, default=True)


class PendingAIAction(Base):
    __tablename__ = "pending_ai_actions"

    id = Column(Integer, primary_key=True, index=True)

    # Identifies the chat session
    session_id = Column(String(100), index=True, nullable=False)

    # Patient associated with the requested action
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)

    # booking, cancellation or rescheduling
    action_type = Column(String(30), nullable=False)

    # Stores doctor ID, appointment date, time and other action details
    action_data = Column(JSON, nullable=False)

    # pending, confirmed, cancelled or expired
    status = Column(String(30), default="pending", nullable=False)

    # Confirmation expiry
    expires_at = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class AIChatSession(Base):
    __tablename__ = "ai_chat_sessions"

    id = Column(Integer, primary_key=True, index=True)

    session_id = Column(String(100), unique=True, index=True, nullable=False)

    patient_id = Column(
        Integer,
        ForeignKey("patients.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    expires_at = Column(DateTime(timezone=True), nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    email = Column(String(150), unique=True, nullable=False, index=True)

    # Store the hashed password, never the original password
    hashed_password = Column(String(255), nullable=False)

    # Public registration will always create patient accounts
    role = Column(String(20), nullable=False, default="patient")

    # Connect the login account to its patient profile
    patient_id = Column(
        Integer,
        ForeignKey("patients.id"),
        unique=True,
        nullable=True
    )

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
