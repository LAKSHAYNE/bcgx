from fastapi import APIRouter

from app.schemas.user import UserCreate, UserOut
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserOut)
def create_user(user: UserCreate):
    return UserService.create_user(user.name, user.email, user.password)
