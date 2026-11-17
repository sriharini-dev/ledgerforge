from fastapi import FastAPI, APIRouter
from app.data import DEPARTMENTS
from app.routers.employees import employees_router
from app.routers.salary import salary_router
from app.routers.attendance import attendance_router
from app.routers.leaves import leaves_router
from app.routers.payslips import router as payslips_router
from app.routers.expenses import expenses_router
from app.routers.payroll_runs import payroll_runs_router
from app.routers.auth import auth_router
from app.routers.tax import tax_router
from app.routers.statutory_reports import statutory_reports_router
from app.routers.reports import reports_router
from app.routers.ui import ui_router

app = FastAPI(
    title="LedgerForge API",
    version="1.0.0-rc1",
    description="Enterprise Workforce, Compensation, General Ledger, Invoicing, Expense, and Payroll Run Automation API",
)

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(employees_router)
api_v1_router.include_router(salary_router)
api_v1_router.include_router(attendance_router)
api_v1_router.include_router(leaves_router)
api_v1_router.include_router(payslips_router)
api_v1_router.include_router(expenses_router)
api_v1_router.include_router(payroll_runs_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(tax_router)
api_v1_router.include_router(statutory_reports_router)
api_v1_router.include_router(reports_router)

app.include_router(api_v1_router)
app.include_router(ui_router)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok"}


@app.get("/api/v1/departments", tags=["Departments"])
def get_departments():
    return {"departments": DEPARTMENTS, "count": len(DEPARTMENTS)}
