# LedgerForge API

Enterprise Workforce, Compensation, Time & Attendance Management API built with FastAPI, SQLAlchemy, and Alembic.

## Run this project in 10 steps

```bash
# 1. Clone the repository
git clone https://github.com/sriharini-dev/ledgerforge.git

# 2. Navigate into the project folder
cd ledgerforge

# 3. Create a virtual environment
python -m venv venv

# 4. Activate the virtual environment
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
# source venv/bin/activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Apply database migrations
alembic upgrade head

# 7. Run the seeder to load workforce, salary, and attendance data
python scripts/seed.py

# 8. Start the development server
uvicorn app.main:app --reload

# 9. Open the interactive API docs in your browser
# Visit: http://127.0.0.1:8000/docs

# 10. Run the test suite
pytest
```

---

## Time & Attendance Policy: Handling Missing Check-out (Task 6)

In biometric and web check-in systems, employees occasionally log their check-in punch in the morning but fail to swipe out at the end of their shift (`check_out = NULL`, flagged with `data_quality_flag: MISSING_CHECKOUT`).

### Official Payroll Resolution Rule:
> **"If checkout is missing: Count as standard 8.0 hours present, 0 overtime, flag for manager regularisation."**

### Why this rule matters:
* **Base Pay Protection (Fairness):**  
  The employee is credited as **Full Day Present (`PRESENT`)** with standard **8.0 hours worked**. They do not unfairly lose a day's salary simply for forgetting an exit punch.
* **Overtime Safeguard (Financial Integrity):**  
  Overtime hours are strictly set to **0.0 hours**. Unverified overtime cannot be claimed without an authentic exit timestamp.
* **Manager Regularisation (Audit Trail):**  
  The row retains `data_quality_flag = 'MISSING_CHECKOUT'`. It is surfaced on monthly audit reports for manager approval and regularization before payroll lock.

---

## Core API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health and database connectivity |
| GET | `/departments` | List all 11 departments |
| GET | `/employees` | List employees with pagination and filters |
| GET | `/docs` | Interactive Swagger API documentation |

## Tech Stack

- **Python 3.12+**
- **FastAPI** — Modern, high-performance web framework
- **SQLAlchemy 2.0** — Robust ORM with type annotations
- **Alembic** — Schema migrations management
- **Pandas** — High-performance data cleaning & chunked ingestion
- **Pytest** — Automated testing framework
