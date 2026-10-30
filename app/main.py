"""
LedgerForge — Main FastAPI Application

Entry point for the LedgerForge API server.

Endpoints:
  GET /health       → Server health check
  GET /departments  → 11 departments list
  GET /employees    → Workforce listing with pagination, search, and filtering
  GET /employees/{id}/salary/current → Effective-dated salary breakdown
  GET /employees/{id}/salary/history → Chronological salary revision history
  POST /employees/{id}/salary/revise → Execute salary revision
  GET /employees/{id}/attendance/summary → Monthly attendance and payroll summary
  POST /leaves/apply  → Submit leave application
  POST /leaves/{id}/approve → Approve leave application
  POST /leaves/{id}/reject  → Reject leave application
  GET /employees/{id}/leave-balance → Current leave balance
"""

from fastapi import FastAPI
from app.data import DEPARTMENTS
from app.routers.employees import employees_router
from app.routers.salary import salary_router
from app.routers.attendance import attendance_router
from app.routers.leaves import leaves_router
from app.routers.payslips import router as payslips_router

# FastAPI application initialization
app = FastAPI(
    title="LedgerForge API",
    version="0.0.1",
    description="Enterprise Workforce, Compensation, Time & Attendance Management API",
)

# Register sub-routers
app.include_router(employees_router)
app.include_router(salary_router)
app.include_router(attendance_router)
app.include_router(leaves_router)
app.include_router(payslips_router)


@app.get("/health", tags=["System"])
def health_check():
    """
    Health Check Endpoint.
    Verifies that the API service is operational.
    """
    return {"status": "ok"}


@app.get("/departments", tags=["Departments"])
def get_departments():
    """
    Get All Departments.
    Returns the company departments list.
    """
    return {"departments": DEPARTMENTS, "count": len(DEPARTMENTS)}
