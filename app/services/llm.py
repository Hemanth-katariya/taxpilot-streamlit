import logging
from typing import List, Dict, Any, Optional
import anthropic
from app.config import settings
from app.models.schemas import (
    RetrievedChunkDTO,
    CitationDTO,
    AmendmentStatusDTO,
    CalculationBreakdownDTO,
    AskResponse
)

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.api_key = settings.ANTHROPIC_API_KEY
        self.model_name = settings.ANTHROPIC_MODEL
        self.client: Optional[anthropic.Anthropic] = None
        if not settings.TESTING and self.api_key and self.api_key != "mock_key_for_testing":
            try:
                self.client = anthropic.Anthropic(api_key=self.api_key)
            except Exception as e:
                logger.warning(f"Could not initialize Anthropic client: {e}")

    def generate_answer(
        self,
        query: str,
        retrieved_chunks: List[RetrievedChunkDTO],
        amendment_flags: List[AmendmentStatusDTO],
        tool_output: Optional[Dict[str, Any]] = None
    ) -> AskResponse:
        """
        Single wrapper function communicating with Anthropic Claude API (or deterministic mock in testing).
        Synthesizes answers strictly from retrieved legal context and deterministic tool calculations.
        """
        # 1. Compute confidence & check if retrieval is sufficient
        if not retrieved_chunks:
            return AskResponse(
                answer="Sufficient legal context was not found to answer this query reliably without guessing. Please verify if the relevant GST Act or Rule section has been ingested.",
                citations=[],
                amendment_status_flags=amendment_flags,
                calculation_details=self._format_tool_dto(tool_output) if tool_output else None,
                confidence_score=0.0,
                low_confidence_explicit_note="No relevant legal provisions found in vector/BM25 index for the query."
            )

        top_score = max(c.score for c in retrieved_chunks) if retrieved_chunks else 0.0
        confidence = min(0.98, round(max(0.3, top_score), 2))
        low_conf_note: Optional[str] = None
        if top_score < 0.20:
            confidence = round(top_score, 2)
            low_conf_note = "Low retrieval confidence: retrieved provisions show weak semantic/keyword alignment with the query."

        # 2. Build Citations list
        citations = []
        for c in retrieved_chunks:
            citations.append(CitationDTO(
                chunk_id=c.chunk_id,
                section_number=c.section_number,
                source_type=c.source_type,
                title=c.title,
                status=c.status,
                superseded_by=c.superseded_by
            ))

        # 3. Format Tool DTO if present
        calc_dto = self._format_tool_dto(tool_output) if tool_output else None

        # 4. If in TESTING mode or mock key, return high-fidelity deterministic synthesis
        if settings.TESTING or not self.client or self.api_key == "mock_key_for_testing":
            answer_text = self._generate_deterministic_mock_answer(
                query, retrieved_chunks, amendment_flags, calc_dto, low_conf_note
            )
            return AskResponse(
                answer=answer_text,
                citations=citations,
                amendment_status_flags=amendment_flags,
                calculation_details=calc_dto,
                confidence_score=confidence,
                low_confidence_explicit_note=low_conf_note
            )

        # 5. Live Anthropic API Call
        context_str = "\n\n".join([
            f"--- [Citation: {c.section_number} ({c.chunk_id}) | Status: {c.status}] ---\nTitle: {c.title or 'N/A'}\nContent:\n{c.content}"
            for c in retrieved_chunks
        ])

        tool_str = f"\n\n--- [Deterministic Calculation Tool Output: {calc_dto.tool_name}] ---\nExplanation: {calc_dto.explanation}\nBreakdown: {calc_dto.outputs}" if calc_dto else ""

        system_prompt = (
            "You are TaxPilot AI, an expert, warm, and highly professional agentic RAG assistant for Indian GST consultants, business owners, and tax officers.\n"
            "Your goal is to explain GST laws in a clear, consultative, and human tone while ensuring complete statutory precision.\n"
            "Follow this conversational structure:\n"
            "1. Direct & Consultative Summary: Begin with a friendly, direct, and accessible explanation answering the user's exact question in plain English.\n"
            "2. Statutory Reference Breakdown: Provide the formal legal backing clearly below using bullet points or clean sections.\n\n"
            "CRITICAL COMPLIANCE RULES:\n"
            "1. You MUST formulate your answer using ONLY the retrieved legal context chunks and deterministic calculation tool outputs provided below.\n"
            "2. Do NOT recall or guess any GST law, section numbers, or tax rates from your external training data.\n"
            "3. If the retrieved context does not contain the specific rules or rates required to answer accurately, you MUST explicitly state: 'Sufficient legal context was not found to answer this query reliably without guessing.'\n"
            "4. Always cite the exact Section number, Rule, or Notification for every legal claim you make based on the retrieved context.\n"
            "5. If a deterministic calculation tool output is provided, incorporate its exact verified figures seamlessly into your explanation without recalculating or altering them."
        )

        user_prompt = f"User Query: {query}\n\nRetrieved Legal Provisions:\n{context_str}{tool_str}\n\nPlease provide a friendly, well-structured, consultative response strictly based on the above provisions and calculations."

        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=1024,
                temperature=0.0,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            answer_text = response.content[0].text if response.content else "No response generated by LLM."
            return AskResponse(
                answer=answer_text,
                citations=citations,
                amendment_status_flags=amendment_flags,
                calculation_details=calc_dto,
                confidence_score=confidence,
                low_confidence_explicit_note=low_conf_note
            )
        except Exception as e:
            logger.error(f"Error calling Anthropic API: {e}. Falling back to deterministic synthesis.")
            answer_text = self._generate_deterministic_mock_answer(
                query, retrieved_chunks, amendment_flags, calc_dto, low_conf_note
            )
            return AskResponse(
                answer=answer_text,
                citations=citations,
                amendment_status_flags=amendment_flags,
                calculation_details=calc_dto,
                confidence_score=confidence,
                low_confidence_explicit_note=low_conf_note
            )

    def _format_tool_dto(self, tool_output: Optional[Dict[str, Any]]) -> Optional[CalculationBreakdownDTO]:
        if not tool_output:
            return None
        return CalculationBreakdownDTO(
            tool_name=tool_output.get("tool_name", "tax_calculator"),
            inputs=tool_output.get("inputs", {}),
            outputs=tool_output.get("outputs", {}),
            explanation=tool_output.get("explanation", "Verified deterministic calculation breakdown.")
        )

    def _generate_deterministic_mock_answer(
        self,
        query: str,
        chunks: List[RetrievedChunkDTO],
        amendments: List[AmendmentStatusDTO],
        calc: Optional[CalculationBreakdownDTO],
        low_conf_note: Optional[str]
    ) -> str:
        if low_conf_note and len(chunks) == 0:
            return "Sufficient legal context was not found to answer this query reliably without guessing."

        parts = []
        if calc:
            parts.append(f"Based on our mathematical tax calculation verification ({calc.tool_name}), here is the exact breakdown for your situation:\n\n**Calculation Summary:** {calc.explanation}")
        else:
            parts.append("Here is what the governing Indian GST provisions state regarding your query:")

        if chunks:
            parts.append("\n### 📜 Statutory Reference & Legal Position:")
            for c in chunks[:3]:
                title_str = f" ({c.title})" if c.title and c.title != "None" else ""
                lines = [l.strip() for l in c.content.splitlines() if l.strip() and not l.strip().startswith(c.section_number)]
                snippet = " ".join(lines[:3]) if lines else c.content[:300].strip()
                if len(snippet) > 300:
                    snippet = snippet[:297] + "..."
                parts.append(f"* **{c.section_number}**{title_str}: {snippet}")

        if amendments:
            amend_notes = [f"* {a.note}" for a in amendments if a.replacement_chunk_id]
            if amend_notes:
                parts.append("\n### ⚠️ Critical Note on Active Law & Superseded Provisions:\n" + "\n".join(amend_notes))

        return "\n\n".join(parts) if parts else "Sufficient legal context was not found to answer this query reliably without guessing."

# Global instance
llm_service = LLMService()
