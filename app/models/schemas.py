from pydantic import BaseModel,Field
from typing import Literal
class LoginRequest(BaseModel):
 user_id:str=Field(min_length=2,max_length=80)
 password:str=Field(min_length=1,max_length=200)
class ChatRequest(BaseModel):
 question:str=Field(min_length=2,max_length=1500)
 history:list[dict]=Field(default_factory=list,max_length=8)
