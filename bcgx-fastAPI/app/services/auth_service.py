from datetime import timedelta

from app.config import settings  # noqa: F401  (loads .env before security reads JWT_SECRET_KEY)
from app.core.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    decode_access_token,
    verify_password,
)
from app.database import SessionLocal
from app.models.permission import Permission
from app.models.user import User
from app.services.errors import AuthError


def require_user(token: str) -> dict:
    """Validate a JWT and return its payload. Every protected service method calls this.

    Graftcode has no auth of its own, so the token travels as a normal argument.
    """
    if token and token.lower().startswith("bearer "):
        token = token[7:]
    payload = decode_access_token(token) if token else None
    if payload is None:
        raise AuthError("Invalid or expired token")
    return payload


class AuthService:
    @staticmethod
    def login(email: str, password: str) -> str:
        """Return a signed JWT access token."""
        with SessionLocal() as db:
            user = db.query(User).filter(User.email == email).first()
            if not user or not verify_password(password, user.password):
                raise AuthError("Invalid email or password")

            permissions = [
                p[0]
                for p in db.query(Permission.permission_name).filter(Permission.user_id == user.id).all()
            ]
            user_data = {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "created_at": user.created_at.isoformat(),
                "updated_at": user.updated_at.isoformat(),
            }

        return create_access_token(
            data={"user": user_data, "permissions": permissions},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        )

    @staticmethod
    def is_token_valid(token: str) -> bool:
        try:
            require_user(token)
            return True
        except AuthError:
            return False
