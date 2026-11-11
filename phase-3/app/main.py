from fastapi import FastAPI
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

app = FastAPI(
    title="LedgerForge API",
    version="0.4.0",
    description="Enterprise Workforce, Compensation, General Ledger, Invoicing, Expense, and Payroll Run Automation API",
)

app.include_router(employees_router)
app.include_router(salary_router)
app.include_router(attendance_router)
app.include_router(leaves_router)
app.include_router(payslips_router)
app.include_router(expenses_router)
app.include_router(payroll_runs_router)
app.include_router(auth_router)
app.include_router(tax_router)
app.include_router(statutory_reports_router)
app.include_router(reports_router)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok"}


@app.get("/departments", tags=["Departments"])
def get_departments():
    return {"departments": DEPARTMENTS, "count": len(DEPARTMENTS)}
