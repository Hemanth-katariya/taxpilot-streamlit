import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.schemas import AskRequest, AskResponse, CalculationBreakdownDTO, StatuteVerificationDTO, ComplianceRiskFlagDTO
from app.agent.graph import agent_graph
from app.services.llm import llm_service

router = APIRouter(prefix="/ask", tags=["ask"])

@router.post("", response_model=AskResponse)
def ask_question(request: AskRequest, db: Session = Depends(get_db)):
    """
    Answer GST law queries by running the LangGraph agentic workflow:
    intent classification, rule-based fact collection, statute verification,
    hybrid retrieval/tool execution, and compliance risk checking.
    """
    try:
        conv_id = request.conversation_id or str(uuid.uuid4())
        
        # Prepare LangGraph input state
        initial_state = {
            "query": request.query,
            "conversation_id": conv_id,
            "is_statute_verification": request.is_statute_verification,
            "claim_to_verify": request.claim_to_verify,
        }

        # Invoke LangGraph agent with checkpointer thread_id and db session
        config = {
            "configurable": {
                "thread_id": conv_id,
                "db": db
            }
        }
        final_state = agent_graph.invoke(initial_state, config=config)

        # Format tool output DTO if present
        tool_output = final_state.get("tool_output")
        calc_dto = llm_service._format_tool_dto(tool_output) if tool_output else None

        # Format verification DTO if present
        ver_dict = final_state.get("verification_result")
        ver_dto = StatuteVerificationDTO.model_validate(ver_dict) if ver_dict else None

        # Format compliance flags
        raw_flags = final_state.get("compliance_risk_flags") or []
        compliance_flags = [ComplianceRiskFlagDTO.model_validate(f) for f in raw_flags]

        return AskResponse(
            answer=final_state.get("answer", ""),
            domain=final_state.get("domain", "Returns"),
            conversation_id=conv_id,
            is_followup_required=final_state.get("is_followup_required", False),
            followup_question=final_state.get("followup_question"),
            citations=final_state.get("citations") or [],
            amendment_status_flags=final_state.get("amendment_flags") or [],
            calculation_details=calc_dto,
            confidence_score=final_state.get("confidence_score", 0.0),
            low_confidence_explicit_note=final_state.get("low_confidence_explicit_note"),
            statute_verification=ver_dto,
            compliance_risk_flags=compliance_flags
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Answer generation failed: {str(e)}")
