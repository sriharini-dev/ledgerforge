"""
Seed Example Script

Idha run pannaa sample data load aagum.
Real project-la idhu database-la data insert pannum.
Ippo namma data already data.py la irukku, so idhu verify pannum.

Run: python -m scripts.seed_example
"""

from app.data import DEPARTMENTS


def seed():
    print("=" * 50)
    print("[SEED] LedgerForge - Seeding Example Data")
    print("=" * 50)
    print()

    for dept in DEPARTMENTS:
        print(f"  [OK] Loaded: {dept['name']} (ID: {dept['id']})")

    print()
    print(f"[DONE] Total departments loaded: {len(DEPARTMENTS)}")
    print("=" * 50)
    print("[OK] Seed complete! You can now start the server.")
    print("   Run: uvicorn app.main:app --reload")
    print("=" * 50)


if __name__ == "__main__":
    seed()
