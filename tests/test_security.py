
import os
from fastapi.testclient import TestClient
from app.main import app
from app import config, db
from app.db import connect, init_db
from app.services.auth_service import (
    hash_password,
    login,
    authenticate,
    logout
)
from app.repositories.collections_repository import (
    monthly,
    payments,
    outstanding
)


def setup_module():
    config.DATABASE_PATH = './data/test_security.db'
    db.DATABASE_PATH = config.DATABASE_PATH

    if os.path.exists(config.DATABASE_PATH):
        os.remove(config.DATABASE_PATH)

    init_db()

    c = connect()

    c.execute(
        "INSERT INTO branches VALUES('HYD','Hyderabad')"
    )
    c.execute(
        "INSERT INTO branches VALUES('MUM','Mumbai')"
    )

    c.execute(
        "INSERT INTO customers VALUES('CUST001','Hyd Customer','HYD','','','2026-01-01')"
    )
    c.execute(
        "INSERT INTO customers VALUES('CUST002','Mumbai Customer','MUM','','','2026-01-01')"
    )

    c.execute(
        "INSERT INTO payments VALUES('P1','L1','CUST001','HYD','2026-12-01','2026-12-02',100,100,'PAID','UPI','R1','')"
    )
    c.execute(
        "INSERT INTO payments VALUES('P2','L2','CUST002','MUM','2026-12-01','2026-12-02',200,200,'PAID','UPI','R2','')"
    )

    c.execute(
        "INSERT INTO users VALUES('hyd',?,'bank_user','HYD',NULL,1)",
        (hash_password('pw'),)
    )
    c.execute(
    "INSERT INTO payments VALUES('P3','L3','CUST001','HYD','2027-01-10','2027-02-05',500,200,'PARTIAL','UPI','R3','')"
)
    c.commit()
    c.close()


# 1. Hyderabad bank user sees only Hyderabad collections
def test_hyd_only():
    profile = {
        'role': 'bank_user',
        'branch_id': 'HYD',
        'customer_id': None
    }

    result = monthly(profile, '2026-12')

    assert result[0]['collected'] == 100


# 2. Customer sees only their own collections
def test_customer_only():
    profile = {
        'role': 'customer',
        'branch_id': None,
        'customer_id': 'CUST001'
    }

    result = monthly(profile, '2026-12')

    assert result[0]['collected'] == 100


# 3. Valid login creates an authenticated session
def test_login_session():
    result = login('hyd', 'pw')

    assert result is not None
    assert authenticate(result['access_token'])['role'] == 'bank_user'


# 4. Invalid password must not create a session
def test_invalid_password():
    assert login('hyd', 'wrong_password') is None


# 5. Invalid session token must be rejected
def test_invalid_session():
    assert authenticate('invalid-token') is None


# 6. Logout must invalidate the session
def test_logout_invalidates_session():
    result = login('hyd', 'pw')

    assert result is not None

    token = result['access_token']

    assert authenticate(token) is not None

    logout(token)

    assert authenticate(token) is None


# 7. Hyderabad user cannot view Mumbai customer's payments
def test_hyd_cannot_view_mumbai_customer_payments():
    profile = {
        'role': 'bank_user',
        'branch_id': 'HYD',
        'customer_id': None
    }

    result = payments(profile, 'CUST002')

    assert result == []


def test_customer_cannot_view_other_customer_payments():
    profile = {
        'role': 'customer',
        'branch_id': None,
        'customer_id': 'CUST001'
    }

    result = payments(profile, 'CUST002')

    assert len(result) == 2

    assert all(
        row['customer_id'] == 'CUST001'
        for row in result
    )


# 9. Hyderabad user cannot view Mumbai customer's outstanding
def test_hyd_cannot_view_mumbai_outstanding():
    profile = {
        'role': 'bank_user',
        'branch_id': 'HYD',
        'customer_id': None
    }

    result = outstanding(profile, 'CUST002', '2026-12')

    assert result['outstanding_amount'] == 0.0
    assert result['payment_count'] == 0


# 10. Customer outstanding query must remain customer-scoped
def test_customer_outstanding_is_scoped():
    profile = {
        'role': 'customer',
        'branch_id': None,
        'customer_id': 'CUST001'
    }

    result = outstanding(profile, 'CUST002', '2026-12')

    assert result['customer_id'] == 'CUST001'
    assert result['outstanding_amount'] == 0.0
    assert result['payment_count'] == 1
# 11. Monthly collections use paid_date, not due_date
def test_partial_payment_monthly_collection():
    profile = {
        'role': 'customer',
        'branch_id': None,
        'customer_id': 'CUST001'
    }

    result = monthly(profile, '2027-02')

    assert result[0]['collected'] == 200


# 12. Outstanding uses due_date and subtracts paid_amount
def test_partial_payment_outstanding():
    profile = {
        'role': 'customer',
        'branch_id': None,
        'customer_id': 'CUST001'
    }

    result = outstanding(profile, 'CUST001', '2027-01')

    assert result['outstanding_amount'] == 300
    assert result['payment_count'] == 1

# 13. API login endpoint should return an access token
def test_api_login():
    with TestClient(app) as client:
        response = client.post(
            "/auth/login",
            json={
                "user_id": "hyd",
                "password": "pw"
            }
        )

        assert response.status_code == 200

        data = response.json()

        assert "access_token" in data
        assert data["user"]["role"] == "bank_user"


# 14. Chat API should reject requests without authentication
def test_chat_rejects_unauthenticated_request():
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "Show monthly collections for December 2026",
                "history": []
            }
        )

        assert response.status_code == 401


# 15. Chat API should accept a valid authenticated request
def test_chat_accepts_authenticated_request():
    with TestClient(app) as client:
        login_response = client.post(
            "/auth/login",
            json={
                "user_id": "hyd",
                "password": "pw"
            }
        )

        assert login_response.status_code == 200

        token = login_response.json()["access_token"]

        response = client.post(
            "/chat",
            headers={
                "Authorization": f"Bearer {token}"
            },
            json={
                "question": "Show monthly collections for December 2026",
                "history": []
            }
        )

        assert response.status_code == 200
        assert "answer" in response.json()
        assert response.json()["answer"]