from fastapi import APIRouter
from controllers.logistics_controller import authenticate_user, get_demo_accounts
from models.schemas import LoginRequest, LoginResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    return authenticate_user(payload)


@router.get("/demo-users")
def demo_users():
    return {"users": get_demo_accounts()}
