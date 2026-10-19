"""
LedgerForge — Main FastAPI Application

Idhu namma app-oda "entry point".
Uvicorn server start pannaa idhu dhan first run aagum.

Endpoints:
  GET /health       → Server alive-aa nu check
  GET /departments  → 11 departments list return pannum
"""

from fastapi import FastAPI
from app.data import DEPARTMENTS

# FastAPI app create pannrom
# title, version, description — idhu /docs page-la show aagum
app = FastAPI(
    title="LedgerForge API",
    version="0.0.1",
    description="A company management API — departments, roles, and employees",
)


@app.get("/health")
def health_check():
    """
    Health Check Endpoint
    Server running-aa illaya nu check panna use pannrom.
    Real companies-la monitoring tools idha call pannudhu.
    """
    return {"status": "ok"}


@app.get("/departments")
def get_departments():
    """
    Get All Departments
    11 departments return pannum.
    """
    return {"departments": DEPARTMENTS, "count": len(DEPARTMENTS)}
