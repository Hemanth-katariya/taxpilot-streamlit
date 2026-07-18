import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.database import Base, DocumentChunk
from app.services.legal_parser import parse_directory
from app.services.ingestion_service import IngestionService
from app.services.bm25_store import bm25_store

@pytest.fixture
def memory_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    yield db
    db.close()

def test_parse_directory_structure():
    chunks = parse_directory("sample_docs")
    assert len(chunks) > 0
    
    # Check that Section 47 exists and status is superseded
    sec_47 = [c for c in chunks if "Section 47" in c["section_number"] and c["source_type"] == "Act" and "Notification" not in c["section_number"]]
    assert len(sec_47) > 0
    assert sec_47[0]["status"] == "superseded"
    assert sec_47[0]["superseded_by"] == "Notification No. 19/2021-Central Tax"

    # Check that Section 50 sub-sections are parsed separately without mid-clause splits
    sec_50 = [c for c in chunks if "Section 50" in c["section_number"]]
    assert len(sec_50) >= 3  # Sub-section (1), (2), (3)
    assert any("Sub-section (1)" in c["section_number"] for c in sec_50)
    assert any("Sub-section (3)" in c["section_number"] for c in sec_50)

def test_ingestion_service_with_memory_db(memory_db):
    res = IngestionService.ingest_directory(memory_db, "sample_docs")
    assert res["status"] == "success"
    assert res["chunks_ingested"] > 0

    # Verify database has chunks
    db_count = memory_db.query(DocumentChunk).count()
    assert db_count == res["chunks_ingested"]

    # Verify BM25 store indexed them
    assert len(bm25_store.chunks) == db_count
    
    # Verify lookup by ID works
    sample_chunk_id = bm25_store.chunks[0]["chunk_id"]
    lookup = bm25_store.get_chunk_by_id(sample_chunk_id)
    assert lookup is not None
    assert lookup["chunk_id"] == sample_chunk_id
