import uuid
import threading
from typing import Dict, Any, Optional
from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun
from app.services.payroll_run_service import PayrollRunService
from app.services.ledger_service import DoubleEntryLedgerService

PAYROLL_MONTHS_18 = [
    "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09",
    "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03",
    "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"
]

JOB_STORE: Dict[str, Dict[str, Any]] = {}
JOB_LOCK = threading.Lock()


class BackgroundJobService:

    @staticmethod
    def create_18_month_payroll_job(operator_id: str = "SYSTEM_ADMIN") -> str:
        job_id = str(uuid.uuid4())
        with JOB_LOCK:
            JOB_STORE[job_id] = {
                "job_id": job_id,
                "job_type": "18_MONTH_PAYROLL",
                "status": "PENDING",
                "total_steps": len(PAYROLL_MONTHS_18),
                "completed_steps": 0,
                "progress_percent": 0.0,
                "current_month": None,
                "operator_id": operator_id,
                "error_message": None,
                "processed_runs": []
            }

        worker_thread = threading.Thread(
            target=BackgroundJobService._run_18_months_worker,
            args=(job_id, operator_id),
            daemon=True
        )
        worker_thread.start()
        return job_id

    @staticmethod
    def get_job_progress(job_id: str) -> Optional[Dict[str, Any]]:
        with JOB_LOCK:
            job_data = JOB_STORE.get(job_id)
            if not job_data:
                return None
            return dict(job_data)

    @staticmethod
    def _run_18_months_worker(job_id: str, operator_id: str) -> None:
        with JOB_LOCK:
            if job_id in JOB_STORE:
                JOB_STORE[job_id]["status"] = "PROCESSING"

        try:
            with DatabaseSessionFactory() as session:
                ledger_service = DoubleEntryLedgerService()
                payroll_service = PayrollRunService(database_session=session, ledger_service=ledger_service)

                for index, month in enumerate(PAYROLL_MONTHS_18, start=1):
                    with JOB_LOCK:
                        JOB_STORE[job_id]["current_month"] = month

                    run_id = f"PR-{month}"
                    existing_run = session.query(PayrollRun).filter(PayrollRun.run_id == run_id).first()

                    if not existing_run or existing_run.status in ["DRAFT", "REVERSED"]:
                        payroll_service.process_payroll_run(payroll_month=month, run_by=operator_id)
                        payroll_service.approve_and_post_to_ledger(payroll_month=month, approver_id=operator_id)
                    elif existing_run.status == "PROCESSED":
                        payroll_service.approve_and_post_to_ledger(payroll_month=month, approver_id=operator_id)

                    progress_percent = round((index / len(PAYROLL_MONTHS_18)) * 100, 2)
                    with JOB_LOCK:
                        JOB_STORE[job_id]["completed_steps"] = index
                        JOB_STORE[job_id]["progress_percent"] = progress_percent
                        JOB_STORE[job_id]["processed_runs"].append(run_id)

            with JOB_LOCK:
                JOB_STORE[job_id]["status"] = "COMPLETED"
                JOB_STORE[job_id]["progress_percent"] = 100.0
                JOB_STORE[job_id]["current_month"] = None

        except Exception as error:
            with JOB_LOCK:
                JOB_STORE[job_id]["status"] = "FAILED"
                JOB_STORE[job_id]["error_message"] = str(error)