from typing import TypedDict, List, Optional, Dict, Any

class AgentState(TypedDict, total=False):
    # Core input state
    query: str
    conversation_id: str
    is_statute_verification: bool
    claim_to_verify: Optional[str]
    section_reference: Optional[str]

    # Intent & Fact collection state
    domain: str
    missing_facts: List[str]
    is_followup_required: bool
    followup_question: Optional[str]
    history_facts: Dict[str, Any]  # Stored facts across turns (e.g., turnover, business_type, state)

    # Retrieval & Tool state
    retrieved_chunks: List[Any]
    amendment_flags: List[Any]
    tool_output: Optional[Dict[str, Any]]

    # Statute Verification mode state
    verification_result: Optional[Dict[str, Any]]

    # Synthesis & Compliance output state
    answer: str
    citations: List[Any]
    confidence_score: float
    low_confidence_explicit_note: Optional[str]
    compliance_risk_flags: List[Dict[str, Any]]
