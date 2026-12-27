
from fastapi import APIRouter, HTTPException, Header, Request

from app.models.schemas import LoginRequest
from app.services import auth_service


router = APIRouter(
    prefix="/auth",
    tags=["authentication"]
)


@router.post("/login")
def login(payload: LoginRequest, request: Request):

    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    result = auth_service.login(
        payload.user_id,
        payload.password,
        client_ip=client_ip
    )

    if not result:
        raise HTTPException(
            status_code=401,
            detail="Invalid user ID or password, or login temporarily locked."
        )

    return result


@router.post("/logout")
def logout(
    authorization: str | None = Header(default=None)
):

    token = (
        authorization.removeprefix("Bearer ").strip()
        if authorization
        else None
    )

    auth_service.logout(token)

    return {"message": "Logged out."}
