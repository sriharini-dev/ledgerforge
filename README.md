# LedgerForge API

A company management API built with FastAPI — departments, roles, and employees.

## Run this project in 10 steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/ledgerforge.git

# 2. Navigate into the project folder
cd ledgerforge

# 3. Create a virtual environment
python -m venv venv

# 4. Activate the virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
# source venv/bin/activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Copy .env.example to .env
copy .env.example .env

# 7. Run the seed script to load sample data
python -m scripts.seed_example

# 8. Start the development server
uvicorn app.main:app --reload

# 9. Open the API docs in your browser
# Visit: http://127.0.0.1:8000/docs

# 10. Run the tests (open a new terminal, activate venv first)
pytest
```

## API Endpoints

| Method | Endpoint       | Description              |
|--------|---------------|--------------------------|
| GET    | `/health`      | Health check             |
| GET    | `/departments` | List all 11 departments  |
| GET    | `/docs`        | Interactive API docs     |

## Tech Stack

- **Python 3.11+**
- **FastAPI** — Modern web framework for APIs
- **Uvicorn** — ASGI server
- **Pytest** — Testing framework

## Version

`v0.0.1` — Initial setup with departments endpoint
