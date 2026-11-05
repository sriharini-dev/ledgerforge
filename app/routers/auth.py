from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_database_session
from app.models.user import User
from app.schemas.auth_schema import LoginRequestSchema, TokenResponseSchema
from app.core.security import verify_password, create_access_token

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


@auth_router.post("/login", response_model=TokenResponseSchema)
def login(
    login_payload: LoginRequestSchema,
    database_session: Session = Depends(get_database_session),
):
    user = (
        database_session.query(User)
        .filter(User.email == login_payload.email)
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated. Contact your administrator.",
        )

    if not verify_password(login_payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token_data = {
        "sub": user.user_id,
        "email": user.email,
        "role": user.role,
        "employee_id": user.employee_id,
    }
    access_token = create_access_token(data=token_data)

    return TokenResponseSchema(
        access_token=access_token,
        token_type="bearer",
        user_id=user.user_id,
        email=user.email,
        role=user.role,
        employee_id=user.employee_id,
    )