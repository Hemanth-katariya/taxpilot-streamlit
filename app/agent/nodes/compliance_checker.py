import re
import logging
from typing import Dict, Any, List
from app.agent.state import AgentState
from app.models.schemas import ComplianceRiskFlagDTO

logger = logging.getLogger(__name__)

def check_compliance_risks(state: AgentState) -> Dict[str, Any]:
    """
    Node 5: Compliance Checker (Rule-Based Audit Alerts)
    After an answer is generated (or follow-up/verification prepared), inspects the query and answer
    against strict rule-based compliance checklists:
      1. INVALID_HSN_FORMAT: HSN codes mentioned must be exact 4, 6, or 8 numeric digits.
      2. ITC_STATUTORY_DEADLINE_RISK: Alerts if ITC claims pertain to prior financial years beyond the 30th November cutoff.
      3. INVALID_GSTIN_FORMAT: Checks GSTIN occurrences against the mandatory 15-character structure.
    """
    query = state.get("query", "")
    answer = state.get("answer", "")
    combined_text = f"{query}\n{answer}"
    
    flags: List[Dict[str, Any]] = list(state.get("compliance_risk_flags") or [])
    existing_codes = {f["code"] for f in flags}

    # 1. Check for INVALID_HSN_FORMAT
    # Find patterns like "HSN code 123", "HSN: 45A", "HSN 12345"
    hsn_matches = re.findall(r'\bHSN(?:\s+code|\s+no\.?)?[:\s-]+([A-Za-z0-9]+)', combined_text, re.IGNORECASE)
    for hsn in hsn_matches:
        hsn_clean = hsn.strip().upper()
        # HSN codes must be purely numeric and length must be exactly 4, 6, or 8 digits
        if not (hsn_clean.isdigit() and len(hsn_clean) in (4, 6, 8)):
            if "INVALID_HSN_FORMAT" not in existing_codes:
                flags.append({
                    "code": "INVALID_HSN_FORMAT",
                    "severity": "HIGH",
                    "description": (
                        f"HSN code '{hsn_clean}' appears invalid. Under Indian GST compliance rules (Notification No. 78/2020-Central Tax), "
                        "HSN codes must be exact 4, 6, or 8 digit numeric strings corresponding to the taxpayer's annual turnover tier."
                    )
                })
                existing_codes.add("INVALID_HSN_FORMAT")
                logger.warning(f"Compliance flag attached: INVALID_HSN_FORMAT for '{hsn_clean}'")

    # 2. Check for ITC_STATUTORY_DEADLINE_RISK
    # If query or answer discusses claiming Input Tax Credit (ITC) / Section 16(4) along with past deadlines or following financial year
    if any(k in combined_text.lower() for k in ["itc", "input tax credit", "section 16(4)", "section 16"]):
        if any(w in combined_text.lower() for w in ["after november", "past november", "beyond november", "december", "january", "february", "march", "deadline", "following financial year", "time barred", "late claim"]):
            if "ITC_STATUTORY_DEADLINE_RISK" not in existing_codes:
                flags.append({
                    "code": "ITC_STATUTORY_DEADLINE_RISK",
                    "severity": "HIGH",
                    "description": (
                        "Input Tax Credit (ITC) eligibility under Section 16(4) of the CGST Act is strictly time-barred after the 30th day of November "
                        "following the end of the financial year to which the invoice/debit note pertains (or the date of furnishing the annual return, "
                        "whichever is earlier). Claiming ITC beyond this statutory cutoff carries severe risks of disallowance, interest (18% p.a. under Section 50(3)), and penalties."
                    )
                })
                existing_codes.add("ITC_STATUTORY_DEADLINE_RISK")
                logger.warning("Compliance flag attached: ITC_STATUTORY_DEADLINE_RISK")

    # 3. Check for INVALID_GSTIN_FORMAT
    # Find patterns like "GSTIN 07AAAAA0000A1Z", "GST Number: ..."
    gstin_matches = re.findall(r'\b(?:GSTIN|GST\s+Number|GST\s+No\.?|GST\s+ID)[:\s-]+([A-Za-z0-9]+)', combined_text, re.IGNORECASE)
    for gstin in gstin_matches:
        gstin_clean = gstin.strip().upper()
        # Indian GSTIN regex: 2 digits state code + 5 letters + 4 digits + 1 letter + 1 alphanumeric + Z + 1 alphanumeric
        gstin_regex = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$'
        if not re.match(gstin_regex, gstin_clean):
            if "INVALID_GSTIN_FORMAT" not in existing_codes:
                flags.append({
                    "code": "INVALID_GSTIN_FORMAT",
                    "severity": "MEDIUM",
                    "description": (
                        f"GSTIN '{gstin_clean}' does not conform to the mandatory 15-character statutory structure under GST law "
                        "(2-digit State Code + 10-character Permanent Account Number (PAN) + 1 Entity Number + 'Z' + Check Digit)."
                    )
                })
                existing_codes.add("INVALID_GSTIN_FORMAT")
                logger.warning(f"Compliance flag attached: INVALID_GSTIN_FORMAT for '{gstin_clean}'")

    logger.info(f"Compliance check completed. Total risk flags: {len(flags)}")
    return {"compliance_risk_flags": flags}
