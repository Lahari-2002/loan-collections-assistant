
from unittest.mock import patch

from fastapi.testclient import TestClient
from app.main import app


# 1. Invalid token must be rejected
def test_invalid_token_returns_401():
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            headers={
                "Authorization": "Bearer invalid-token"
            },
            json={
                "question": "Show monthly collections for December 2026",
                "history": []
            }
        )

        assert response.status_code == 401


# 2. Unexpected agent errors must return a safe response
def test_unexpected_agent_error_returns_safe_message():
    with TestClient(app) as client:

        # Login using the default admin account
        login_response = client.post(
            "/auth/login",
            json={
                "user_id": "admin",
                "password": "Admin@123"
            }
        )

        assert login_response.status_code == 200

        token = login_response.json()["access_token"]

        # Simulate an unexpected internal agent error
        with patch(
            "app.controllers.chat_controller.answer",
            side_effect=RuntimeError(
                "Sensitive internal database error"
            )
        ):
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

        data = response.json()

        assert data["mode"] == "safe_error_fallback"

        assert (
            "Sensitive internal database error"
            not in data["answer"]
        )

        assert "No data was changed" in data["answer"]


# 3. Invalid chat request must be rejected by Pydantic
def test_invalid_chat_request_is_rejected():
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "question": "",
                "history": []
            }
        )

        assert response.status_code == 422
