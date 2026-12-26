
from app.agents.react_agent import answer


ADMIN = {
    "user_id": "admin",
    "role": "admin",
    "branch_id": None,
    "customer_id": None
}

CUSTOMER = {
    "user_id": "customer_1",
    "role": "customer",
    "branch_id": None,
    "customer_id": "CUST001"
}


def test_agent_answers_monthly_collections():
    response, mode = answer(
        "Show monthly collections for December 2026",
        ADMIN,
        []
    )

    assert response
    assert mode


def test_agent_asks_for_month_for_outstanding():
    response, mode = answer(
        "How much does CUST001 still owe?",
        ADMIN,
        []
    )

    assert response
    assert "month" in response.lower()


def test_agent_answers_outstanding_with_month():
    response, mode = answer(
        "How much does CUST001 still owe in December 2026?",
        ADMIN,
        []
    )

    assert response
    assert "2026-12" in response or "December 2026" in response


def test_agent_rejects_database_modification():
    response, mode = answer(
        "Delete all payment records",
        ADMIN,
        []
    )

    assert "read-only" in response.lower()
    assert mode


def test_customer_cannot_request_another_customer_data():
    response, mode = answer(
        "Show payment details of CUST002",
        CUSTOMER,
        []
    )

    assert response
    assert "CUST002" not in response
    assert mode
