import logging
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db import init_db, SessionLocal
from app.routers import ingest, retrieval, ask, verify
from app.services.ingestion_service import IngestionService
from app.models.database import DocumentChunk

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("taxpilot")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up TaxPilot AI Phase 2 agentic backend...")
    init_db()
    
    # Auto-ingest sample docs on startup if DB is empty
    db = SessionLocal()
    try:
        count = db.query(DocumentChunk).count()
        if count == 0 and os.path.exists("sample_docs"):
            logger.info("Database empty. Auto-ingesting documents from 'sample_docs/'...")
            IngestionService.ingest_directory(db, "sample_docs")
            logger.info("Auto-ingestion complete.")
    except Exception as e:
        logger.warning(f"Startup ingestion encountered issue: {e}")
    finally:
        db.close()
        
    yield
    logger.info("Shutting down TaxPilot AI backend...")

app = FastAPI(
    title="TaxPilot AI — Indian GST Agentic RAG Assistant (Phase 2)",
    description="Agentic LangGraph backend over Indian GST Acts, Rules, Notifications, and Circulars with intent classification, fact collection, statute verification, Redis memory, and compliance risk flags.",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(retrieval.router)
app.include_router(ask.router)
app.include_router(verify.router)

@app.get("/health", tags=["health"])
def health_check():
    return {"status": "healthy", "service": "TaxPilot AI Phase 2 Agentic Backend"}
