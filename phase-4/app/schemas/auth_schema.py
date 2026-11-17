from typing import Optional
from pydantic import BaseModel, EmailStr


class LoginRequestSchema(BaseModel):
    email: EmailStr
    password: str


class TokenResponseSchema(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    role: str
    employee_id: Optional[str] = None