import time
import uuid
import logging
from datetime import datetime
from fastapi import FastAPI, APIRouter, Request, Response, status
from sqlalchemy import select, func, text

from app.data import DEPARTMENTS
from app.database import DatabaseSessionFactory
from app.core.logging_config import configure_json_logging, logger
from app.models.invoice import Client, Invoice, InvoiceItem, InvoicePayment
from app.models.vendor import Vendor
from app.models.expense import Expense
from app.services.financial_seed_service import seed_all_financials, seed_all_financials_if_needed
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
from app.routers.exports import exports_router
from app.routers.ui import ui_router
from app.core.openapi_examples import setup_custom_openapi

configure_json_logging()

app = FastAPI(
    title="LedgerForge API",
    version="1.0.0-rc1",
    description="Enterprise Workforce, Compensation, General Ledger, Invoicing, Expense, and Payroll Run Automation API",
)

app.openapi = lambda: setup_custom_openapi(app)

@app.middleware("http")
async def json_logging_middleware(request: Request, call_next):
    start_time = time.perf_counter()
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
    extra_record = logging.LogRecord(
        name="app.request",
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg=f"{request.method} {request.url.path} -> {response.status_code} in {duration_ms}ms",
        args=(),
        exc_info=None,
    )
    extra_record.request_id = request_id
    extra_record.method = request.method
    extra_record.path = request.url.path
    extra_record.status_code = response.status_code
    extra_record.duration_ms = duration_ms
    logger.handle(extra_record)
    response.headers["X-Request-ID"] = request_id
    return response

@app.on_event("startup")
def startup_event():
    seed_all_financials_if_needed()

api_v1_router = APIRouter(prefix="/api/v1")

@api_v1_router.post("/admin/seed-financials", tags=["Admin Data Seeding"])
def run_financial_seed():
    return seed_all_financials()

@api_v1_router.get("/admin/financial-counts", tags=["Admin Data Seeding"])
def get_financial_counts():
    with DatabaseSessionFactory() as session:
        return {
            "clients": session.scalar(select(func.count()).select_from(Client)),
            "invoices": session.scalar(select(func.count()).select_from(Invoice)),
            "invoice_items": session.scalar(select(func.count()).select_from(InvoiceItem)),
            "invoice_payments": session.scalar(select(func.count()).select_from(InvoicePayment)),
            "vendors": session.scalar(select(func.count()).select_from(Vendor)),
            "expenses": session.scalar(select(func.count()).select_from(Expense)),
        }

@api_v1_router.get("/admin/all-table-counts", tags=["Admin Data Seeding"])
def get_all_table_counts():
    with DatabaseSessionFactory() as session:
        table_names = [
            "departments",
            "roles",
            "employees",
            "employee_assignments",
            "salary_components",
            "salary_revisions",
            "salary_structures",
            "holidays",
            "leave_types",
            "leave_balances",
            "leave_requests",
            "attendance",
            "users",
            "tax_slabs",
            "tax_parameters",
            "statutory_rates",
            "payroll_runs",
            "payroll_items",
            "clients",
            "invoices",
            "invoice_items",
            "invoice_payments",
            "vendors",
            "expenses",
        ]
        counts = {}
        for tbl in table_names:
            try:
                res = session.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
                counts[tbl] = res
            except Exception as e:
                counts[tbl] = None
        return counts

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
api_v1_router.include_router(exports_router)

app.include_router(api_v1_router)
app.include_router(ui_router)

@app.get("/health", tags=["System"])
def health_check(response: Response):
    try:
        with DatabaseSessionFactory() as session:
            session.execute(text("SELECT 1")).scalar()
        return {
            "status": "ok",
            "health": "healthy",
            "database": "connected",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "version": "1.0.0-rc1",
        }
    except Exception as e:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }

@app.get("/api/v1/departments", tags=["Departments"])
def get_departments():
    return {"departments": DEPARTMENTS, "count": len(DEPARTMENTS)}
