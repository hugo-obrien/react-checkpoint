import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))

from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import Admin
from app.security import hash_password


def main() -> None:
    login = "admin"
    password = settings.admin_password

    db = SessionLocal()
    try:
        existing = db.scalar(select(Admin).where(Admin.login == login))
        if existing:
            print(f"Admin '{login}' already exists; skipping (password unchanged).")
            return

        admin = Admin(login=login, password_hash=hash_password(password))
        db.add(admin)
        db.commit()
        print(f"Created admin '{login}'.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
