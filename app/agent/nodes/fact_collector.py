import re
import logging
from typing import Dict, Any, List
from app.agent.state import AgentState

logger = logging.getLogger(__name__)

def collect_facts(state: AgentState) -> Dict[str, Any]:
    """
    Node 2: Fact Collector
    Rule-based check per domain before answering: checks if the query is missing information
    the retrieved provisions actually depend on (e.g. state, turnover, business category).
    If so, returns a follow-up question directly and marks `is_followup_required = True`.
    Uses session history (`history_facts`) across conversation turns so known facts survive across turns.
    """
    query = state.get("query", "")
    q_lower = query.lower()
    domain = state.get("domain", "")
    history_facts = state.get("history_facts") or {}
    
    missing_facts: List[str] = []
    followup_question = None
    is_followup_required = False

    # Extract turnover fact from current query or history
    has_turnover = "turnover" in history_facts
    if not has_turnover:
        if any(w in q_lower for w in ["turnover", "lakh", "crore", "rs.", "rs ", "rupees"]) and re.search(r'\d+', q_lower):
            has_turnover = True
            history_facts["turnover"] = True

    # Extract business category / type from current query or history
    has_business_type = "business_type" in history_facts
    if not has_business_type:
        if any(w in q_lower for w in ["manufacturer", "restaurant", "service provider", "trader", "supplier of goods", "supplier of services", "services"]):
            has_business_type = True
            history_facts["business_type"] = True

    # Extract state / location from current query or history
    has_state = "state" in history_facts
    if not has_state:
        if any(w in q_lower for w in ["state", "ut", "inter-state", "interstate", "intra-state", "intrastate", "delhi", "maharashtra", "karnataka", "gujarat", "cgst", "igst"]):
            has_state = True
            history_facts["state"] = True

    # Domain-specific rule checks
    if domain == "Composition":
        # Check if query asks for personalized eligibility, opting in, or liability without stating turnover or category
        if any(k in q_lower for k in ["i want to opt", "can i opt", "am i eligible", "my tax liability", "opt for composition", "eligibility and what is my"]):
            if not has_turnover:
                missing_facts.append("aggregate annual turnover")
            if not has_business_type:
                missing_facts.append("business category (manufacturer, restaurant service, or other service provider)")
            
            if missing_facts:
                is_followup_required = True
                missing_str = " and ".join(missing_facts)
                followup_question = (
                    f"To determine exact composition scheme eligibility and tax liability under Section 10, "
                    f"please clarify your {missing_str}."
                )

    elif domain == "Registration":
        # Check if asking if registration is mandatory without stating state or turnover
        if any(k in q_lower for k in ["do i need to register", "is registration compulsory", "am i required to register", "registration required"]):
            if not has_turnover:
                missing_facts.append("aggregate annual turnover")
            if not has_state:
                missing_facts.append("State/UT of taxable supply")
            
            if missing_facts:
                is_followup_required = True
                missing_str = " and ".join(missing_facts)
                followup_question = (
                    f"To determine whether GST registration is mandatory under Section 22 or Section 24, "
                    f"please specify your {missing_str}."
                )

    elif domain == "Place of Supply":
        # Check if asking for place of supply calculation without stating location of supplier/recipient
        if any(k in q_lower for k in ["what is the place of supply for my", "determine place of supply", "is it inter or intra"]):
            if not has_state:
                missing_facts.append("location of supplier and place of supply (State/UT)")
                is_followup_required = True
                followup_question = (
                    "To determine the exact place of supply and whether IGST or CGST/SGST applies, "
                    "please clarify the location of the supplier and the place of delivery/service (State/UT)."
                )

    # If follow-up required, set answer directly
    result = {
        "missing_facts": missing_facts,
        "is_followup_required": is_followup_required,
        "history_facts": history_facts
    }
    if is_followup_required and followup_question:
        logger.info(f"Fact Collector blocking for follow-up on domain '{domain}'. Missing: {missing_facts}")
        result.update({
            "followup_question": followup_question,
            "answer": followup_question,
            "confidence_score": 1.0,
            "citations": []
        })
    else:
        logger.info(f"Fact Collector check passed for domain '{domain}'. Proceeding to retrieval/verification.")

    return result
