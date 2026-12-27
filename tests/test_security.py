
import hashlib
from datetime import datetime, timedelta, timezone

import pytest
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


@pytest.fixture(scope="module", autouse=True)
def test_database(tmp_path_factory):
    # Create a separate temporary database for these tests.
    temp_dir = tmp_path_factory.mktemp("security_tests")
    test_db_path = str(temp_dir / "test_security.db")

    # Temporarily redirect database configuration.
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(config, "DATABASE_PATH", test_db_path)
    monkeypatch.setattr(db, "DATABASE_PATH", test_db_path)

    try:
        init_db()
        conn = connect()

        # Branches
        conn.execute(
            "INSERT INTO branches VALUES('HYD', 'Hyderabad')"
        )
        conn.execute(
            "INSERT INTO branches VALUES('MUM', 'Mumbai')"
        )

        # Customers
        conn.execute(
            "INSERT INTO customers VALUES"
            "('CUST001', 'Hyd Customer', 'HYD', '', '', '2026-01-01')"
        )
        conn.execute(
            "INSERT INTO customers VALUES"
            "('CUST002', 'Diya Nair', 'HYD', '', '', '2026-01-01')"
        )
        conn.execute(
            "INSERT INTO customers VALUES"
            "('CUST003', 'Mumbai Customer', 'MUM', '', '', '2026-01-01')"
        )

        # Loans
        conn.execute(
            """
            INSERT INTO loans VALUES(
                'L1', 'CUST001', 'HYD', 'Personal',
                10000, 10, '2026-01-01', 12, 'ACTIVE'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO loans VALUES(
                'L2', 'CUST002', 'HYD', 'Home',
                20000, 8, '2026-01-01', 24, 'ACTIVE'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO loans VALUES(
                'L3', 'CUST001', 'HYD', 'Vehicle',
                15000, 9, '2026-01-01', 18, 'ACTIVE'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO loans VALUES(
                'L4', 'CUST003', 'MUM', 'Personal',
                12000, 11, '2026-01-01', 12, 'ACTIVE'
            )
            """
        )

        # Payments
        conn.execute(
            """
            INSERT INTO payments VALUES(
                'P1', 'L1', 'CUST001', 'HYD',
                '2026-12-01', '2026-12-02',
                100, 100, 'PAID', 'UPI', 'R1', ''
            )
            """
        )
        conn.execute(
            """
            INSERT INTO payments VALUES(
                'P2', 'L2', 'CUST002', 'HYD',
                '2026-12-01', '2026-12-02',
                200, 200, 'PAID', 'UPI', 'R2', ''
            )
            """
        )
        conn.execute(
            """
            INSERT INTO payments VALUES(
                'P3', 'L3', 'CUST001', 'HYD',
                '2027-01-10', '2027-02-05',
                500, 200, 'PARTIAL', 'UPI', 'R3', ''
            )
            """
        )
        conn.execute(
            """
            INSERT INTO payments VALUES(
                'P4', 'L4', 'CUST003', 'MUM',
                '2026-12-01', '2026-12-02',
                300, 300, 'PAID', 'UPI', 'R4', ''
            )
            """
        )

        # Hyderabad bank user
        conn.execute(
            """
            INSERT INTO users
            VALUES('hyd', ?, 'bank_user', 'HYD', NULL, 1)
            """,
            (hash_password('pw'),)
        )

        conn.commit()
        conn.close()

        yield

    finally:
        monkeypatch.undo()


# 1. Hyderabad bank user sees only Hyderabad collections
def test_hyd_only():
    profile = {
        'role': 'bank_user',
        'branch_id': 'HYD',
        'customer_id': None
    }

    result = monthly(profile, '2026-12')

    assert result[0]['collected'] == 300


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

    result = payments(profile, 'CUST003')

    assert result == []


# 8. Customer cannot view another customer's payments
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

    result = outstanding(profile, 'CUST003', '2026-12')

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


# 16. Five failed attempts should block further login attempts
def test_login_rate_limit():
    ip = "192.0.2.101"

    for _ in range(5):
        assert login("hyd", "wrong_password", ip) is None

    # Correct password must also be blocked during lockout.
    assert login("hyd", "pw", ip) is None


# 17. Expired lockout should allow a fresh attempt
def test_login_lockout_expiry():
    ip = "192.0.2.102"

    for _ in range(5):
        login("hyd", "wrong_password", ip)

    attempt_key = hashlib.sha256(
        f"hyd|{ip}".encode()
    ).hexdigest()

    conn = connect()

    try:
        past = (
            datetime.now(timezone.utc)
            - timedelta(minutes=10)
        ).isoformat()

        conn.execute(
            """
            UPDATE login_attempts
            SET locked_until = ?
            WHERE attempt_key = ?
            """,
            (past, attempt_key)
        )

        conn.commit()

    finally:
        conn.close()

    assert login("hyd", "pw", ip) is not None


# 18. Successful login should reset failed attempts
def test_successful_login_resets_attempts():
    ip = "192.0.2.103"

    for _ in range(4):
        assert login("hyd", "wrong_password", ip) is None

    # Successful login clears previous failures.
    assert login("hyd", "pw", ip) is not None

    # Four new failures should not cause a lockout.
    for _ in range(4):
        assert login("hyd", "wrong_password", ip) is None

    # Fifth new failure should cause a lockout.
    assert login("hyd", "wrong_password", ip) is None
    assert login("hyd", "pw", ip) is None


# 19. A payment with a mismatched customer branch must not be counted
def test_hyd_does_not_count_mismatched_branch_payment():
    conn = connect()

    try:
        # This payment claims to belong to Hyderabad,
        # but its customer and loan belong to Mumbai.
        conn.execute(
            """
            INSERT INTO payments VALUES(
                'P5', 'L4', 'CUST003', 'HYD',
                '2026-12-01', '2026-12-02',
                900, 900, 'PAID', 'UPI', 'R5', ''
            )
            """
        )

        conn.commit()

    finally:
        conn.close()

    profile = {
        'role': 'bank_user',
        'branch_id': 'HYD',
        'customer_id': None
    }

    result = monthly(profile, '2026-12')

    # Only the two genuine Hyderabad payments are counted.
    assert result[0]['collected'] == 300
