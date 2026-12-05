"""Create (or promote) an admin or HR user from the command line.

Usage:
    python -m app.create_admin admin@example.com StrongPass123 admin
    python -m app.create_admin hr@example.com StrongPass123 hr
"""
import sys

from app import models
from app.auth import hash_password
from app.database import SessionLocal

VALID_ROLES = {"admin", "hr", "employee"}


def main():
    if len(sys.argv) != 4 or sys.argv[3] not in VALID_ROLES:
        print("Usage: python -m app.create_admin <email> <password> <admin|hr|employee>")
        sys.exit(1)

    email, password, role = sys.argv[1].lower(), sys.argv[2], sys.argv[3]
    if len(password) < 8:
        print("Password must be at least 8 characters")
        sys.exit(1)

    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.email == email).first()
        if user:
            user.role = role
            user.hashed_password = hash_password(password)
            action = "Updated"
        else:
            user = models.User(email=email, hashed_password=hash_password(password), role=role)
            db.add(user)
            action = "Created"
        db.commit()
        print(f"{action} {role} user: {email}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
