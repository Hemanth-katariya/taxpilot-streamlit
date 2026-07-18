import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.schemas import StatuteVerifyRequest, StatuteVerifyResponse, StatuteVerificationDTO, ComplianceRiskFlagDTO
from app.agent.graph import agent_graph

router = APIRouter(prefix="/verify", tags=["verify"])

@router.post("", response_model=StatuteVerifyResponse)
def verify_statute_claim(request: StatuteVerifyRequest, db: Session = Depends(get_db)):
    """
    Dedicated Statute Verification mode endpoint:
    Given a claim or section reference, retrieves the exact current text of the relevant provision,
    its amendment history (`superseded_by`), and returns an explicit true/false/partially-true verification.
    """
    try:
        conv_id = request.conversation_id or str(uuid.uuid4())
        
        initial_state = {
            "query": request.query,
            "conversation_id": conv_id,
            "is_statute_verification": True,
            "claim_to_verify": request.claim_to_verify or request.query,
            "section_reference": request.section_reference
        }

        config = {
            "configurable": {
                "thread_id": conv_id,
                "db": db
            }
        }
        final_state = agent_graph.invoke(initial_state, config=config)

        ver_dict = final_state.get("verification_result")
        if not ver_dict:
            raise HTTPException(status_code=500, detail="Statute verification failed to generate structured result.")

        ver_dto = StatuteVerificationDTO.model_validate(ver_dict)
        raw_flags = final_state.get("compliance_risk_flags") or []
        compliance_flags = [ComplianceRiskFlagDTO.model_validate(f) for f in raw_flags]

        return StatuteVerifyResponse(
            domain="Statute Verification",
            conversation_id=conv_id,
            verification_result=ver_dto,
            compliance_risk_flags=compliance_flags
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Statute verification failed: {str(e)}")
