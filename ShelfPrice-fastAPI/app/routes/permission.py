from fastapi import APIRouter, Depends

from app.dependency.auth import oauth2_scheme
from app.schemas.permission import PermissionCreate, PermissionOut
from app.services.permission_service import PermissionService

router = APIRouter(prefix="/permissions", tags=["Permissions"])


@router.post("/", response_model=PermissionOut)
def add_permission(permission: PermissionCreate, token: str = Depends(oauth2_scheme)):
    return PermissionService.add_permission(token, permission.user_id, permission.permission_name)
