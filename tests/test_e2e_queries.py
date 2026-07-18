import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.database import Base, DocumentChunk
from app.services.ingestion_service import IngestionService
from app.db import get_db
from app.main import app

@pytest.fixture(scope="module")
def e2e_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    # Ingest full sample corpus
    IngestionService.ingest_directory(db, "sample_docs")
    
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app, raise_server_exceptions=True)
    yield client
    app.dependency_overrides.clear()
    db.close()


def test_e2e_query_1_section_9_levy(e2e_client):
    """
    Query 1: Levy and collection of central tax under Section 9(1).
    Expected citation: Section 9
    """
    res = e2e_client.post("/ask", json={"query": "What are the general provisions and scope for levy and collection of tax under GST?"})
    assert res.status_code == 200
    data = res.json()
    assert data["confidence_score"] > 0.0
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 9" in s for s in cited_sections), f"Expected 'Section 9' in citations, got {cited_sections}"


def test_e2e_query_2_petroleum_exclusion(e2e_client):
    """
    Query 2: Petroleum crude and fuels under Section 9(2).
    Expected citation: Section 9
    """
    res = e2e_client.post("/ask", json={"query": "Which petroleum items and fuels are subject to notification for GST central tax levy?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 9" in s for s in cited_sections)


def test_e2e_query_3_reverse_charge(e2e_client):
    """
    Query 3: Reverse charge mechanism under Section 9(3).
    Expected citation: Section 9
    """
    res = e2e_client.post("/ask", json={"query": "Can the Government specify categories where tax is payable on reverse charge basis by recipient?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 9" in s for s in cited_sections)


def test_e2e_query_4_composition_threshold(e2e_client):
    """
    Query 4: Composition scheme turnover threshold and eligibility under Section 10(1).
    Expected citation: Section 10
    """
    res = e2e_client.post("/ask", json={"query": "Who is eligible for composition levy and what is the turnover threshold under Section 10(1)?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 10" in s for s in cited_sections)


def test_e2e_query_5_composition_services(e2e_client):
    """
    Query 5: Composition rate for service providers under Section 10(2A).
    Expected citation: Section 10
    """
    res = e2e_client.post("/ask", json={"query": "What is the composition scheme tax liability rate for service providers under Section 10(2A)?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 10" in s for s in cited_sections)


def test_e2e_query_6_rule_61_return_form(e2e_client):
    """
    Query 6: Return filing in Form GSTR-3B under Rule 61.
    Expected citation: Rule 61
    """
    res = e2e_client.post("/ask", json={"query": "What form is used for furnishing monthly return electronically by registered persons under Rule 61?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Rule 61" in s for s in cited_sections)


def test_e2e_query_7_late_fee_superseded_check(e2e_client):
    """
    Query 7: Amendment and currency resolution check for Section 47 vs Notification No. 19/2021-Central Tax.
    Expected: Surfacing Notification No. 19/2021-Central Tax and showing amendment flags.
    """
    res = e2e_client.post("/ask", json={"query": "What is the late fee for delay in filing GSTR-3B return under Section 47 and has it been rationalised by notification?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Notification No. 19/2021-Central Tax" in s for s in cited_sections)
    assert not any(s == "Section 47" and c["status"] == "superseded" for c, s in zip(data["citations"], cited_sections))


def test_e2e_query_8_late_fee_calculation(e2e_client):
    """
    Query 8: Deterministic late fee tool calculation + citation.
    Expected tool execution: late_fee (days_late=10, tax_amount=15000.0) -> total_late_fee=500.0.
    """
    res = e2e_client.post("/ask", json={"query": "Calculate late fee for 10 days delay on a GST liability of Rs 15000 under Section 47"})
    assert res.status_code == 200
    data = res.json()
    assert data["calculation_details"] is not None
    assert data["calculation_details"]["tool_name"] == "late_fee"
    assert data["calculation_details"]["outputs"]["total_late_fee"] == 500.0
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Notification No. 19/2021-Central Tax" in s for s in cited_sections)


def test_e2e_query_9_interest_calculation_and_citation(e2e_client):
    """
    Query 9: Deterministic interest tool calculation + Section 50(1) citation.
    Expected tool execution: interest -> 3600.0, plus citation for Section 50.
    """
    res = e2e_client.post("/ask", json={"query": "What is the simple interest under Section 50 for Rs 100000 delayed by 73 days at 18% rate?"})
    assert res.status_code == 200
    data = res.json()
    assert data["calculation_details"] is not None
    assert data["calculation_details"]["tool_name"] == "interest"
    assert round(data["calculation_details"]["outputs"]["interest_amount"], 2) == 3600.0
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 50" in s for s in cited_sections)


def test_e2e_query_10_wrongful_itc_interest(e2e_client):
    """
    Query 10: Interest rate on wrongful ITC claim under Section 50(3).
    Expected citation: Section 50
    """
    res = e2e_client.post("/ask", json={"query": "What is the interest rate when input tax credit (ITC) has been wrongly availed and utilised under Section 50(3)?"})
    assert res.status_code == 200
    data = res.json()
    cited_sections = [c["section_number"] for c in data["citations"]]
    assert any("Section 50" in s for s in cited_sections)


def test_e2e_query_11_verify_section_16_4_itc_claim(e2e_client):
    """
    Query 11 (Statute Verification): Consultant says Section 16(4) allows ITC claim till December of the following year.
    Expected: Domain 'Statute Verification', verification_status 'false', exact provision cited.
    """
    res = e2e_client.post("/verify", json={
        "query": "Verify claim: consultant says Section 16(4) allows ITC claim till December of the following year",
        "claim_to_verify": "consultant says Section 16(4) allows ITC claim till December of the following year"
    })
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()
    assert data["domain"] == "Statute Verification"
    ver = data["verification_result"]
    assert ver["verification_status"] == "false"
    assert "30th November" in ver["explanation"] or "thirtieth day of November" in ver["explanation"]


def test_e2e_query_12_verify_section_47_late_fee_claim(e2e_client):
    """
    Query 12 (Statute Verification): Claim that Section 47 imposes uncapped late fee of Rs 100 per day.
    Expected: verification_status 'false' under current law due to Notification No. 19/2021 caps.
    """
    res = e2e_client.post("/verify", json={
        "query": "Verify claim: Section 47 imposes an uncapped late fee of Rs 100 per day without turnover limit",
        "claim_to_verify": "Section 47 imposes an uncapped late fee of Rs 100 per day without turnover limit"
    })
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()
    ver = data["verification_result"]
    assert ver["verification_status"] == "false"
    assert "Notification No. 19/2021" in ver["explanation"]


def test_e2e_query_13_verify_section_50_interest_claim(e2e_client):
    """
    Query 13 (Statute Verification): Claim that simple interest under Section 50(1) on delayed payment is 18% p.a.
    Expected: verification_status 'true'.
    """
    res = e2e_client.post("/verify", json={
        "query": "Verify claim: simple interest under Section 50(1) on delayed payment is 18% per annum",
        "claim_to_verify": "simple interest under Section 50(1) on delayed payment is 18% per annum"
    })
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()
    ver = data["verification_result"]
    assert ver["verification_status"] == "true"


def test_e2e_query_14_composition_followup_blocked(e2e_client):
    """
    Query 14 (Fact Collection Follow-up): Asking to opt for composition without stating turnover or business category.
    Expected: is_followup_required = True, domain = Composition, followup_question returned.
    """
    res = e2e_client.post("/ask", json={"query": "I want to opt for composition scheme. Am I eligible and what is my tax liability?"})
    assert res.status_code == 200
    data = res.json()
    assert data["domain"] == "Composition"
    assert data["is_followup_required"] is True
    assert data["followup_question"] is not None
    assert "turnover" in data["followup_question"] and "category" in data["followup_question"]


def test_e2e_query_15_composition_followup_resolved_in_turn_2(e2e_client):
    """
    Query 15 (Multi-turn Checkpointer Resolution): User provides facts in Turn 1, then asks Composition question in Turn 2.
    Expected: Turn 2 resolves without follow-up block because facts survived in checkpointer memory.
    """
    conv_id = "test-e2e-turn-resolution-123"
    
    # Turn 1: State facts
    res1 = e2e_client.post("/ask", json={
        "query": "My aggregate annual turnover is Rs 70 lakh and I run a restaurant service.",
        "conversation_id": conv_id
    })
    assert res1.status_code == 200
    
    # Turn 2: Ask question
    res2 = e2e_client.post("/ask", json={
        "query": "Can I opt for composition scheme and what is my exact tax rate under Section 10(2A)?",
        "conversation_id": conv_id
    })
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["is_followup_required"] is False
    assert data2["confidence_score"] > 0.0

