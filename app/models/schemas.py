from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class RetrievedChunkDTO(BaseModel):
    chunk_id: str
    source_type: str
    section_number: str
    title: Optional[str] = None
    content: str
    effective_date: Optional[str] = None
    status: str
    superseded_by: Optional[str] = None
    score: float = 0.0
    amended_from_chunk_id: Optional[str] = None
    currency_status_note: Optional[str] = None

class RetrieveRequest(BaseModel):
    query: str
    top_k: Optional[int] = None

class RetrieveResponse(BaseModel):
    query: str
    results: List[RetrievedChunkDTO]
    has_superseded_replacements: bool = False

class IngestRequest(BaseModel):
    source_directory: Optional[str] = "sample_docs"
    file_paths: Optional[List[str]] = None

class IngestResponse(BaseModel):
    status: str
    chunks_ingested: int
    details: List[str] = []

class CitationDTO(BaseModel):
    chunk_id: str
    section_number: str
    source_type: str
    title: Optional[str] = None
    status: str
    superseded_by: Optional[str] = None

class AmendmentStatusDTO(BaseModel):
    chunk_id: str
    original_status: str
    replacement_chunk_id: Optional[str] = None
    note: str

class CalculationBreakdownDTO(BaseModel):
    tool_name: str
    inputs: Dict[str, Any]
    outputs: Dict[str, Any]
    explanation: str

class ComplianceRiskFlagDTO(BaseModel):
    code: str
    severity: str
    description: str

class StatuteVerificationDTO(BaseModel):
    verification_status: str  # "true", "false", "partially_true"
    claim_analyzed: str
    current_provision_text: str
    amendment_history: List[AmendmentStatusDTO] = []
    explanation: str
    citations: List[CitationDTO] = []

class AskRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    is_statute_verification: bool = False
    claim_to_verify: Optional[str] = None

class AskResponse(BaseModel):
    answer: str
    domain: Optional[str] = None
    conversation_id: Optional[str] = None
    is_followup_required: bool = False
    followup_question: Optional[str] = None
    citations: List[CitationDTO] = []
    amendment_status_flags: List[AmendmentStatusDTO] = []
    calculation_details: Optional[CalculationBreakdownDTO] = None
    confidence_score: float
    low_confidence_explicit_note: Optional[str] = None
    statute_verification: Optional[StatuteVerificationDTO] = None
    compliance_risk_flags: List[ComplianceRiskFlagDTO] = []

class StatuteVerifyRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    claim_to_verify: Optional[str] = None
    section_reference: Optional[str] = None

class StatuteVerifyResponse(BaseModel):
    domain: str = "Statute Verification"
    conversation_id: Optional[str] = None
    verification_result: StatuteVerificationDTO
    compliance_risk_flags: List[ComplianceRiskFlagDTO] = []
