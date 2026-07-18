import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.database import Base, DocumentChunk
from app.models.schemas import RetrievedChunkDTO
from app.services.currency_resolver import CurrencyResolver

@pytest.fixture
def db_with_amendment_chain():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    # Create old superseded Section 47
    old_chunk = DocumentChunk(
        chunk_id="CGST_ACT_SEC_47",
        source_type="Act",
        section_number="Section 47",
        title="Levy of late fee",
        content="Old uncapped late fee of Rs 100 per day up to Rs 5000.",
        status="superseded",
        superseded_by="Notification No. 19/2021-Central Tax"
    )

    # Create replacement active Notification
    new_chunk = DocumentChunk(
        chunk_id="NOTIF_19_2021_CT",
        source_type="Notification",
        section_number="Notification No. 19/2021-Central Tax",
        title="Rationalisation of late fee for delay in filing GSTR-3B",
        content="Late fee capped at Rs 500 for Nil return and Rs 2000 for AATO <= 1.5 Cr.",
        status="in_force",
        superseded_by=None
    )

    db.add(old_chunk)
    db.add(new_chunk)
    db.commit()
    yield db
    db.close()

def test_resolve_in_force_chunk_unchanged(db_with_amendment_chain):
    dto = RetrievedChunkDTO(
        chunk_id="CGST_ACT_SEC_50",
        source_type="Act",
        section_number="Section 50",
        content="Interest at 18%",
        status="in_force"
    )
    res, flag = CurrencyResolver.resolve_currency(dto, db_with_amendment_chain)
    assert res.chunk_id == "CGST_ACT_SEC_50"
    assert flag is None

def test_resolve_superseded_chunk_returns_replacement(db_with_amendment_chain):
    old_dto = RetrievedChunkDTO(
        chunk_id="CGST_ACT_SEC_47",
        source_type="Act",
        section_number="Section 47",
        content="Old uncapped late fee of Rs 100 per day up to Rs 5000.",
        status="superseded",
        superseded_by="Notification No. 19/2021-Central Tax",
        score=0.85
    )
    res, flag = CurrencyResolver.resolve_currency(old_dto, db_with_amendment_chain)
    assert res.chunk_id == "NOTIF_19_2021_CT"
    assert res.section_number == "Notification No. 19/2021-Central Tax"
    assert res.status == "in_force"
    assert res.score == 0.85  # Preserved rank/score
    assert res.amended_from_chunk_id == "CGST_ACT_SEC_47"
    assert "SUPERSEDED" in res.currency_status_note

    assert flag is not None
    assert flag.chunk_id == "CGST_ACT_SEC_47"
    assert flag.replacement_chunk_id == "NOTIF_19_2021_CT"
    assert "superseded" in flag.original_status
