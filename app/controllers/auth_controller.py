from fastapi import APIRouter,HTTPException,Header
from app.models.schemas import LoginRequest
from app.services import auth_service
router=APIRouter(prefix='/auth',tags=['authentication'])
@router.post('/login')
def login(payload:LoginRequest):
 x=auth_service.login(payload.user_id,payload.password)
 if not x:raise HTTPException(401,'Invalid user ID or password.')
 return x
@router.post('/logout')
def logout(authorization:str|None=Header(default=None)):
 token=authorization.removeprefix('Bearer ').strip() if authorization else None;auth_service.logout(token);return {'message':'Logged out.'}
