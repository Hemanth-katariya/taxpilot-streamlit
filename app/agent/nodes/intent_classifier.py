import re
import logging
from typing import Dict, Any
from app.agent.state import AgentState

logger = logging.getLogger(__name__)

# Valid 11 GST domains as required
DOMAINS = [
    "Registration",
    "ITC",
    "Refunds",
    "Reverse Charge",
    "Composition",
    "E-Way Bills",
    "Place of Supply",
    "Exports/Imports",
    "Returns",
    "Penalties",
    "Statute Verification"
]

def classify_intent(state: AgentState) -> Dict[str, Any]:
    """
    Node 1: Intent Classifier
    Classifies each query into one of the 11 GST domains using predictable rules and keyword checking.
    Also identifies whether the query should be routed to the high-value Statute Verification mode.
    """
    query = state.get("query", "")
    q_lower = query.lower()
    
    # If we are in an active follow-up loop, preserve the domain and follow-up status
    if state.get("domain") and state.get("is_followup_required"):
        logger.info(f"Preserving active domain '{state.get('domain')}' during follow-up conversation.")
        return {"domain": state.get("domain")}
    
    # Check explicit Statute Verification triggers first
    if (
        state.get("is_statute_verification") or
        state.get("claim_to_verify") or
        state.get("section_reference") or
        any(trigger in q_lower for trigger in [
            "verify claim", "verify section", "verify whether", "verify if",
            "consultant says", "is it true that", "verify section 16(4)",
            "verify section 47", "verify section 50", "check claim",
            "check section", "verify claim under section"
        ]) or
        re.search(r'\b(?:verify|check)\s+section\s+\d+', q_lower)
    ):
        logger.info(f"Classified domain for query '{query[:50]}...': Statute Verification")
        return {"domain": "Statute Verification", "is_statute_verification": True}

    # Domain classification rules
    if any(k in q_lower for k in ["late fee", "interest", "penalty", "penalties", "fine", "section 47", "section 50", "delay in filing", "wrongful itc"]):
        domain = "Penalties"
    elif any(k in q_lower for k in ["reverse charge", "rcm", "section 9(3)", "section 9(4)"]):
        domain = "Reverse Charge"
    elif any(k in q_lower for k in ["composition", "section 10", "composition scheme", "composition levy"]):
        domain = "Composition"
    elif any(k in q_lower for k in ["itc", "input tax credit", "section 16", "section 17", "blocked credit"]):
        domain = "ITC"
    elif any(k in q_lower for k in ["registration", "register", "threshold for registration", "section 22", "section 24"]):
        domain = "Registration"
    elif any(k in q_lower for k in ["refund", "section 54", "accumulated itc refund", "export refund"]):
        domain = "Refunds"
    elif any(k in q_lower for k in ["e-way", "eway", "rule 138", "way bill"]):
        domain = "E-Way Bills"
    elif any(k in q_lower for k in ["place of supply", "pos", "igst act section", "inter-state supply", "interstate supply"]):
        domain = "Place of Supply"
    elif any(k in q_lower for k in ["export", "import", "zero rated", "sez", "customs"]):
        domain = "Exports/Imports"
    elif any(k in q_lower for k in ["return", "gstr", "gstr-3b", "gstr-1", "rule 61", "filing", "due date"]):
        domain = "Returns"
    else:
        # Fallback / General check
        domain = "Returns"

    logger.info(f"Classified domain for query '{query[:50]}...': {domain}")
    return {"domain": domain}
