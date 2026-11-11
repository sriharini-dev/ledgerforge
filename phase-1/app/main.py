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
"""

from fastapi import FastAPI
from app.data import DEPARTMENTS
from app.routers.employees import employees_router
from app.routers.salary import salary_router

# FastAPI application initialization
app = FastAPI(
    title="LedgerForge API",
    version="0.0.1",
    description="A company organizational & financial management API — departments, roles, employees, and compensation",
)

# Register sub-routers
app.include_router(employees_router)
app.include_router(salary_router)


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
