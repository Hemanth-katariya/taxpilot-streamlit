import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.database import Base, DocumentChunk
from app.services.ingestion_service import IngestionService
from app.services.retriever import hybrid_retriever

@pytest.fixture
def populated_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    IngestionService.ingest_directory(db, "sample_docs")
    yield db
    db.close()

def test_hybrid_retrieval_and_currency_check(populated_db):
    query = "What is the late fee for delay in filing GSTR-3B return under Section 47?"
    results, flags, has_replacements = hybrid_retriever.retrieve_and_rerank(query, db=populated_db, top_k_final=5)
    
    assert len(results) > 0
    
    # Ensure that if Section 47 was matched, it was replaced by Notification No. 19/2021-Central Tax
    has_notif_19 = any("Notification No. 19/2021-Central Tax" in r.section_number for r in results)
    has_superseded_sec_47 = any(r.section_number == "Section 47" and r.status == "superseded" for r in results)
    
    # We should NOT see raw superseded Section 47 without replacement
    assert not has_superseded_sec_47
    assert has_notif_19
    assert has_replacements or any(f.replacement_chunk_id is not None for f in flags)

def test_hybrid_retrieval_interest_query(populated_db):
    query = "Interest rate on delayed payment of GST under Section 50"
    results, flags, has_replacements = hybrid_retriever.retrieve_and_rerank(query, db=populated_db, top_k_final=3)
    assert len(results) > 0
    assert any("Section 50" in r.section_number for r in results)
