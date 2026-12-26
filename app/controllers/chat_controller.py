import logging
from fastapi import APIRouter,Header,HTTPException
from app.models.schemas import ChatRequest
from app.services.auth_service import authenticate
from app.agents.react_agent import answer
from app.services.metrics_service import snapshot
log=logging.getLogger(__name__);router=APIRouter(prefix='/chat',tags=['chat'])
@router.post('')
def chat(payload:ChatRequest,authorization:str|None=Header(default=None)):
 token=authorization.removeprefix('Bearer ').strip() if authorization else None;p=authenticate(token)
 if not p:raise HTTPException(401,'Your session expired. Please sign in again.')
 try:
  text,mode=answer(payload.question,p,payload.history);log.info('chat_completed user_id=%s role=%s mode=%s',p['user_id'],p['role'],mode);return {'answer':text,'mode':mode,'metrics':snapshot()}
 except ValueError as e:return {'answer':str(e),'mode':'validation_fallback','metrics':snapshot()}
 except Exception:
  log.exception('chat_request_failed');return {'answer':"Sorry, I couldn't process that request. Please try again. No data was changed.",'mode':'safe_error_fallback','metrics':snapshot()}
