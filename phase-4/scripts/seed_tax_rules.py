import sys
from pathlib import Path

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.database import DatabaseSessionFactory
from app.services.tax_seed_service import seed_tax_and_statutory_defaults

if __name__ == "__main__":
    db = DatabaseSessionFactory()
    try:
        seed_tax_and_statutory_defaults(db)
        print("Tax rules and statutory parameters seeded successfully.")
    finally:
        db.close()
