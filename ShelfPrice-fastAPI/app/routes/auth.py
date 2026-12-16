from fastapi import APIRouter

from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import AuthService

router = APIRouter(tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest):
    return {"access_token": AuthService.login(request.email, request.password), "token_type": "bearer"}
