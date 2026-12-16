from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.user import User
from app.services.dto import UserData
from app.services.errors import ValidationError


class UserService:
    @staticmethod
    def create_user(name: str, email: str, password: str) -> UserData:
        if not name or not password or "@" not in (email or ""):
            raise ValidationError("name, a valid email and password are required")
        with SessionLocal() as db:
            user = User(name=name, email=email, password=hash_password(password))
            db.add(user)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                raise ValidationError("A user with this email already exists")
            db.refresh(user)
            return UserData.from_row(user)
