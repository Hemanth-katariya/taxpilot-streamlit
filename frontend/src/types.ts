export interface CitationDTO {
  chunk_id: string;
  section_number: string;
  source_type: string;
  title?: string | null;
  status: string;
  superseded_by?: string | null;
}

export interface AmendmentStatusDTO {
  chunk_id: string;
  original_status: string;
  replacement_chunk_id?: string | null;
  note: string;
}

export interface CalculationBreakdownDTO {
  tool_name: string;
  inputs: Record<string, any>;
  outputs: Record<string, any>;
  explanation: string;
}

export interface ComplianceRiskFlagDTO {
  risk_code: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  title: string;
  description: string;
}

export interface AskResponse {
  answer: string;
  citations: CitationDTO[];
  amendment_status_flags: AmendmentStatusDTO[];
  calculation_details?: CalculationBreakdownDTO | null;
  confidence_score: number;
  low_confidence_explicit_note?: string | null;
  conversation_id?: string | null;
  domain?: string | null;
  is_followup_required?: boolean;
  followup_question?: string | null;
  compliance_risk_flags?: ComplianceRiskFlagDTO[];
}

export interface StatuteVerificationDTO {
  section_number: string;
  claim_checked?: string | null;
  verification_status: "true" | "false" | "partially_true";
  explanation: string;
  current_governing_text: string;
  amendment_history: string[];
}

export interface StatuteVerifyResponse {
  domain: string;
  verification_result: StatuteVerificationDTO;
  citations: CitationDTO[];
  amendment_status_flags: AmendmentStatusDTO[];
  compliance_risk_flags: ComplianceRiskFlagDTO[];
  confidence_score: number;
}
