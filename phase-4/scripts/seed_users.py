import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import Base, DatabaseSessionFactory, database_engine
from app.models.user import User
from app.models.employee import Employee
from app.core.security import hash_password


def seed_demo_users():
    Base.metadata.create_all(bind=database_engine)

    demo_users = [
        {
            "user_id": "USR-ADMIN-01",
            "email": "admin@ledgerforge.io",
            "plain_password": "AdminPassword@123",
            "role": "ADMIN",
            "employee_id": None,
            "is_active": True,
        },
        {
            "user_id": "USR-HR-01",
            "email": "hr@ledgerforge.io",
            "plain_password": "HrPassword@123",
            "role": "HR",
            "employee_id": "EMP-0002",
            "is_active": True,
        },
        {
            "user_id": "USR-EMP-01",
            "email": "employee1@ledgerforge.io",
            "plain_password": "EmployeePassword@123",
            "role": "EMPLOYEE",
            "employee_id": "EMP-0011",
            "is_active": True,
        },
        {
            "user_id": "USR-EMP-02",
            "email": "employee2@ledgerforge.io",
            "plain_password": "EmployeePassword@123",
            "role": "EMPLOYEE",
            "employee_id": "EMP-0012",
            "is_active": True,
        },
        {
            "user_id": "USR-DEACTIVATED-01",
            "email": "fired@ledgerforge.io",
            "plain_password": "FiredPassword@123",
            "role": "EMPLOYEE",
            "employee_id": "EMP-0089",
            "is_active": False,
        },
    ]

    with DatabaseSessionFactory() as session:
        for user_data in demo_users:
            existing = session.query(User).filter(User.email == user_data["email"]).first()
            if not existing:
                emp_id = user_data["employee_id"]
                if emp_id:
                    emp_exists = session.query(Employee).filter(Employee.employee_id == emp_id).first()
                    if not emp_exists:
                        emp_id = None
                new_user = User(
                    user_id=user_data["user_id"],
                    email=user_data["email"],
                    hashed_password=hash_password(user_data["plain_password"]),
                    role=user_data["role"],
                    employee_id=emp_id,
                    is_active=user_data["is_active"],
                )
                session.add(new_user)
                session.commit()
        print("Demo users successfully seeded with hashed passwords!")


if __name__ == "__main__":
    seed_demo_users()