from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.schemas import IngestRequest, IngestResponse
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/ingest", tags=["ingest"])

@router.post("", response_model=IngestResponse)
def ingest_documents(request: IngestRequest = IngestRequest(), db: Session = Depends(get_db)):
    """
    Trigger ingestion pipeline on a folder of GST legal documents (`sample_docs/`)
    or specific file paths. Chunks by exact legal boundaries, saving to PostgreSQL,
    BM25, and Qdrant.
    """
    try:
        if request.file_paths and len(request.file_paths) > 0:
            res = IngestionService.ingest_files(db, request.file_paths)
        else:
            dir_path = request.source_directory or "sample_docs"
            res = IngestionService.ingest_directory(db, dir_path)
        return IngestResponse(**res)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")
