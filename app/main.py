from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.db import seed_db
from app.logging_config import setup_logging
from app.controllers.auth_controller import router as auth_router
from app.controllers.chat_controller import router as chat_router
@asynccontextmanager
async def lifespan(app:FastAPI):
 setup_logging();seed_db();yield
app=FastAPI(title='Loan Collections Assistant',version='1.0.0',lifespan=lifespan)
app.include_router(auth_router);app.include_router(chat_router)
@app.get('/health')
def health():return {'status':'ok'}
