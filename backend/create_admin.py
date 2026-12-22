
from getpass import getpass

import models
from database import engine, SessionLocal
from auth import hash_password


def create_admin():
    # Ensure database tables exist
    models.Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        print("\n===== CREATE ADMIN ACCOUNT =====\n")

        email = input("Enter admin email: ").strip().lower()

        if not email or "@" not in email:
            print("Invalid email address.")
            return

        # Check whether the email is already registered
        existing_user = db.query(models.User).filter(
            models.User.email == email
        ).first()

        if existing_user:
            print("An account with this email already exists.")
            print("No changes were made.")
            return

        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm admin password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        admin = models.User(
            email=email,
            hashed_password=hash_password(password),
            role="admin",
            patient_id=None,
            is_active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdmin account created successfully!")
        print("Admin ID:", admin.id)
        print("Admin email:", admin.email)
        print("Role:", admin.role)

    except Exception as error:
        db.rollback()
        print("Could not create admin account:", error)

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
