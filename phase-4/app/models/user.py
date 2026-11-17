from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String
from app.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(String(50), primary_key=True, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="EMPLOYEE", index=True)
    employee_id = Column(String(50), ForeignKey("employees.employee_id"), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)