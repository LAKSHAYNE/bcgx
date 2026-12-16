from app.database import SessionLocal
from app.models.permission import Permission
from app.models.user import User
from app.services.auth_service import require_user
from app.services.dto import PermissionData
from app.services.errors import AuthError, ForbiddenError, NotFoundError, ValidationError

ADMIN = "ADMIN"


def _has_permission(db, user_id: int, name: str) -> bool:
    return (
        db.query(Permission)
        .filter(Permission.user_id == user_id, Permission.permission_name == name)
        .first()
        is not None
    )


def _grant(db, user_id: int, permission_name: str) -> PermissionData:
    if not db.query(User).filter(User.id == user_id).first():
        raise NotFoundError("User not found")
    existing = (
        db.query(Permission)
        .filter(Permission.user_id == user_id, Permission.permission_name == permission_name)
        .first()
    )
    if existing:  # idempotent: don't stack duplicate rows
        return PermissionData.from_row(existing)
    permission = Permission(user_id=user_id, permission_name=permission_name)
    db.add(permission)
    db.commit()
    db.refresh(permission)
    return PermissionData.from_row(permission)


class PermissionService:
    @staticmethod
    def add_permission(token: str, user_id: int, permission_name: str) -> PermissionData:
        """Grant a permission. Caller must currently hold ADMIN.

        ADMIN is checked against the database, not the token's `permissions`
        claim, so revoking ADMIN takes effect immediately.
        """
        payload = require_user(token)
        caller_id = (payload.get("user") or {}).get("id")
        if caller_id is None:
            raise AuthError("Invalid or expired token")
        permission_name = (permission_name or "").strip()
        if not permission_name:
            raise ValidationError("permission_name is required")

        with SessionLocal() as db:
            if not _has_permission(db, caller_id, ADMIN):
                raise ForbiddenError("ADMIN permission required")
            return _grant(db, user_id, permission_name)


def grant_admin_by_email(email: str) -> PermissionData:
    """Bootstrap helper for the CLI (app/scripts/grant_admin.py). Not exposed over REST or Graft."""
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise NotFoundError(f"No user with email {email}")
        return _grant(db, user.id, ADMIN)
