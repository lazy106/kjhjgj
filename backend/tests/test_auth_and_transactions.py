from datetime import date
from decimal import Decimal


def _auth(client, email="a@b.com", password="password123"):
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_register_login_me(client):
    h = _auth(client)
    r = client.get("/api/v1/auth/me", headers=h)
    assert r.status_code == 200
    assert r.json()["email"] == "a@b.com"


def test_transactions_crud_and_insights(client):
    h = _auth(client, email="c@d.com")
    # Manually create transactions via the ORM through a quick seed endpoint-less path:
    from app.db import SessionLocal
    from app.models.transaction import Transaction
    from app.models.user import User

    with SessionLocal() as db:
        user = db.query(User).filter_by(email="c@d.com").one()
        db.add_all(
            [
                Transaction(
                    user_id=user.id,
                    txn_date=date(2024, 1, 15),
                    description="UBER TRIP",
                    debit=Decimal("250.00"),
                    credit=Decimal("0"),
                    category="Transport",
                ),
                Transaction(
                    user_id=user.id,
                    txn_date=date(2024, 2, 15),
                    description="UBER TRIP",
                    debit=Decimal("300.00"),
                    credit=Decimal("0"),
                    category="Transport",
                ),
                Transaction(
                    user_id=user.id,
                    txn_date=date(2024, 3, 15),
                    description="UBER TRIP",
                    debit=Decimal("280.00"),
                    credit=Decimal("0"),
                    category="Transport",
                ),
                Transaction(
                    user_id=user.id,
                    txn_date=date(2024, 3, 1),
                    description="SALARY",
                    debit=Decimal("0"),
                    credit=Decimal("5000.00"),
                    category="Salary",
                ),
            ]
        )
        db.commit()

    r = client.get("/api/v1/transactions", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 4

    # Update category
    txn_id = data[0]["id"]
    r = client.patch(
        f"/api/v1/transactions/{txn_id}",
        headers=h,
        json={"category": "Travel"},
    )
    assert r.status_code == 200
    assert r.json()["category"] == "Travel"

    # Insights
    r = client.get("/api/v1/insights", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert float(body["total_debit"]) == 830.0
    assert float(body["total_credit"]) == 5000.0
    assert any(rc["description"].lower().startswith("uber") for rc in body["recurring"])

    # CSV export
    r = client.get("/api/v1/transactions/export.csv", headers=h)
    assert r.status_code == 200
    assert "date,description,debit,credit,category,notes" in r.text

    # Chat (no LLM configured → fallback)
    r = client.post("/api/v1/chat", headers=h, json={"message": "How am I doing?"})
    assert r.status_code == 200
    assert isinstance(r.json()["reply"], str)


def test_categorize_rules():
    from app.services.categorizer import categorize_by_rules

    assert categorize_by_rules("UBER TRIP HELP.UBER.COM") == "Transport"
    assert categorize_by_rules("SWIGGY*ORDER") == "Food & Dining"
    assert categorize_by_rules("Netflix monthly subscription") == "Subscriptions"
    assert categorize_by_rules("ATM CASH WITHDRAWAL") == "Cash"
    assert categorize_by_rules("xyz unknown vendor 12345") == "Other"
