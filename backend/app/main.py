from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db

from app.routes.auth import router as auth_router
from app.routes.documents import router as document_router
from app.routes.patients import router as patient_router
from app.routes.chat import router as chat_router
from app.routes.conversations import router as conversations_router
from app.routes.research import router as research_router


app = FastAPI(
    title=settings.APP_NAME,
    description="Intelligent Healthcare Document Processing and Clinical Research Assistant",
    version="1.0.0"
)


origins = [
    "http://localhost:5173"
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Register application routes
app.include_router(auth_router)
app.include_router(document_router)
app.include_router(patient_router)
app.include_router(chat_router)
app.include_router(conversations_router)
app.include_router(research_router)


@app.get("/")
def home():

    return {
        "message": "Welcome to MediIntel AI API",
        "status": "Running"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "MediIntel AI Backend"
    }


@app.get("/db-health")
def database_health(
    db: Session = Depends(get_db)
):

    db.execute(text("SELECT 1"))

    return {
        "status": "connected",
        "database": settings.DB_NAME,
        "message": "MySQL connection successful"
    }