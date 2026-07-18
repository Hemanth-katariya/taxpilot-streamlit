import re
from typing import Dict, Any, Optional

def gst_split(
    amount: float,
    rate: float,
    is_interstate: bool,
    is_tax_inclusive: bool = False
) -> Dict[str, Any]:
    """
    Split a GST amount into Taxable Value, CGST, SGST, or IGST.
    """
    if is_tax_inclusive:
        taxable_value = amount / (1.0 + rate / 100.0)
        total_tax = amount - taxable_value
        total_amount = amount
    else:
        taxable_value = amount
        total_tax = amount * (rate / 100.0)
        total_amount = taxable_value + total_tax

    if is_interstate:
        igst = total_tax
        cgst = 0.0
        sgst = 0.0
    else:
        cgst = total_tax / 2.0
        sgst = total_tax / 2.0
        igst = 0.0

    explanation = (
        f"GST Split for amount Rs. {amount:,.2f} at {rate}% rate "
        f"({'inclusive' if is_tax_inclusive else 'exclusive'} of tax, "
        f"{'Inter-state (IGST)' if is_interstate else 'Intra-state (CGST+SGST)'}): "
        f"Taxable Value = Rs. {taxable_value:,.2f}, CGST = Rs. {cgst:,.2f}, "
        f"SGST = Rs. {sgst:,.2f}, IGST = Rs. {igst:,.2f}, Total = Rs. {total_amount:,.2f}."
    )

    return {
        "taxable_value": taxable_value,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "total_amount": total_amount,
        "rate": rate,
        "is_interstate": is_interstate,
        "is_tax_inclusive": is_tax_inclusive,
        "explanation": explanation
    }


def late_fee(
    days_late: int,
    tax_amount: float,
    is_nil_return: bool = False,
    annual_turnover: Optional[float] = None
) -> Dict[str, Any]:
    """
    Calculate GST late fee under Section 47 of the CGST Act and relevant notifications.
    """
    if is_nil_return or tax_amount <= 0:
        daily_cgst = 10.0
        daily_sgst = 10.0
        # Notification No. 19/2021-Central Tax caps for Nil returns
        if annual_turnover is not None and annual_turnover <= 15000000:
            max_cgst = 250.0
            max_sgst = 250.0
        else:
            max_cgst = 250.0
            max_sgst = 250.0
    else:
        daily_cgst = 25.0
        daily_sgst = 25.0
        # Turnover-based rationalized caps under Notification No. 19/2021-Central Tax
        if annual_turnover is not None:
            if annual_turnover <= 15000000:  # <= 1.5 Crore
                max_cgst = 1000.0
                max_sgst = 1000.0
            elif annual_turnover <= 50000000:  # <= 5 Crore
                max_cgst = 2500.0
                max_sgst = 2500.0
            else:  # > 5 Crore
                max_cgst = 5000.0
                max_sgst = 5000.0
        else:
            # Statutory general maximum under Section 47 is Rs 5,000 per Act (Rs 10,000 total) unless specified
            max_cgst = 5000.0
            max_sgst = 5000.0

    raw_cgst = daily_cgst * days_late
    raw_sgst = daily_sgst * days_late

    cgst_late_fee = min(raw_cgst, max_cgst)
    sgst_late_fee = min(raw_sgst, max_sgst)
    total_late_fee = cgst_late_fee + sgst_late_fee

    is_capped = (cgst_late_fee < raw_cgst) or (sgst_late_fee < raw_sgst)
    cap_note = f" (capped under applicable turnover tier/statutory maximum of Rs. {max_cgst+max_sgst:,.0f})" if is_capped else ""

    explanation = (
        f"Late Fee for {days_late} days delay on {'Nil return' if is_nil_return else f'tax liability of Rs. {tax_amount:,.2f}'}: "
        f"CGST Late Fee = Rs. {cgst_late_fee:,.2f}, SGST Late Fee = Rs. {sgst_late_fee:,.2f}, "
        f"Total Late Fee = Rs. {total_late_fee:,.2f}{cap_note} per Section 47."
    )

    return {
        "days_late": days_late,
        "tax_amount": tax_amount,
        "is_nil_return": is_nil_return,
        "annual_turnover": annual_turnover,
        "cgst_late_fee": cgst_late_fee,
        "sgst_late_fee": sgst_late_fee,
        "total_late_fee": total_late_fee,
        "explanation": explanation
    }


def interest(
    tax_amount: float,
    days_late: int,
    rate: float = 18.0
) -> Dict[str, Any]:
    """
    Calculate simple interest under Section 50(1) of the CGST Act.
    Standard rate is 18% p.a. calculated on a daily basis: (tax * rate * days) / 36500.
    """
    interest_amount = (tax_amount * rate * days_late) / (365.0 * 100.0)

    explanation = (
        f"Interest under Section 50(1) on delayed tax payment of Rs. {tax_amount:,.2f} "
        f"for {days_late} days at {rate}% p.a.: Rs. {interest_amount:,.2f}."
    )

    return {
        "tax_amount": tax_amount,
        "days_late": days_late,
        "rate": rate,
        "interest_amount": interest_amount,
        "explanation": explanation
    }


def composition_tax(
    turnover: float,
    business_type: str
) -> Dict[str, Any]:
    """
    Calculate tax liability under Section 10 (Composition Scheme).
    Rates:
    - manufacturer / trader: 1% (0.5% CGST + 0.5% SGST)
    - restaurant: 5% (2.5% CGST + 2.5% SGST)
    - service_provider (Section 10(2A)): 6% (3% CGST + 3% SGST)
    """
    btype = business_type.lower().strip()
    if "restaurant" in btype:
        cgst_rate = 2.5
        sgst_rate = 2.5
    elif "service" in btype:
        cgst_rate = 3.0
        sgst_rate = 3.0
    else:  # manufacturer, trader, distributor, etc.
        cgst_rate = 0.5
        sgst_rate = 0.5

    cgst = turnover * (cgst_rate / 100.0)
    sgst = turnover * (sgst_rate / 100.0)
    total_tax = cgst + sgst
    total_rate = cgst_rate + sgst_rate

    explanation = (
        f"Composition Scheme Tax under Section 10 for {business_type} on turnover of Rs. {turnover:,.2f} "
        f"at {total_rate}% rate ({cgst_rate}% CGST + {sgst_rate}% SGST): "
        f"CGST = Rs. {cgst:,.2f}, SGST = Rs. {sgst:,.2f}, Total Tax = Rs. {total_tax:,.2f}."
    )

    return {
        "turnover": turnover,
        "business_type": business_type,
        "cgst": cgst,
        "sgst": sgst,
        "total_tax": total_tax,
        "rate": total_rate,
        "explanation": explanation
    }


def execute_tool_if_needed(query: str) -> Optional[Dict[str, Any]]:
    """
    Inspect the query to determine if a deterministic tax calculation tool should be executed.
    Extracts parameters using regex and runs the exact Python function.
    """
    q_lower = query.lower()

    # 1. Late fee check
    if "late fee" in q_lower or "delay" in q_lower and ("section 47" in q_lower or "liability" in q_lower or "return" in q_lower):
        days_match = re.search(r'(\d+)\s*days?', q_lower)
        amount_match = re.search(r'(?:rs\.?|rupees|liability\s*of|amount\s*of)?\s*(?:rs\.?)?\s*([0-9,]+(?:\.[0-9]+)?)', q_lower)
        if days_match:
            days = int(days_match.group(1))
            # Extract numbers
            numbers = [float(n.replace(',', '')) for n in re.findall(r'\b\d+(?:,\d+)*(?:\.\d+)?\b', query)]
            tax_amount = 0.0
            turnover = None
            for num in numbers:
                if num != days and num > tax_amount:
                    # If there's a large number, determine if it's tax or turnover
                    if "turnover" in q_lower and num > 1000000:
                        turnover = num
                    else:
                        tax_amount = num
            is_nil = "nil" in q_lower or tax_amount == 0.0
            res = late_fee(days_late=days, tax_amount=tax_amount, is_nil_return=is_nil, annual_turnover=turnover)
            return {
                "tool_name": "late_fee",
                "inputs": {"days_late": days, "tax_amount": tax_amount, "is_nil_return": is_nil, "annual_turnover": turnover},
                "outputs": res,
                "explanation": res["explanation"]
            }

    # 2. Interest check
    if "interest" in q_lower or ("section 50" in q_lower and "delay" in q_lower):
        days_match = re.search(r'(\d+)\s*days?', q_lower)
        rate_match = re.search(r'(\d+(?:\.\d+)?)\s*%', q_lower)
        if days_match:
            days = int(days_match.group(1))
            rate = float(rate_match.group(1)) if rate_match else 18.0
            numbers = [float(n.replace(',', '')) for n in re.findall(r'\b\d+(?:,\d+)*(?:\.\d+)?\b', query)]
            tax_amount = 0.0
            for num in numbers:
                if num != days and num != rate and num > tax_amount:
                    tax_amount = num
            if tax_amount > 0:
                res = interest(tax_amount=tax_amount, days_late=days, rate=rate)
                return {
                    "tool_name": "interest",
                    "inputs": {"tax_amount": tax_amount, "days_late": days, "rate": rate},
                    "outputs": res,
                    "explanation": res["explanation"]
                }

    # 3. Composition tax check
    if "composition" in q_lower or ("section 10" in q_lower and "turnover" in q_lower):
        numbers = [float(n.replace(',', '')) for n in re.findall(r'\b\d+(?:,\d+)*(?:\.\d+)?\b', query)]
        turnover = max(numbers) if numbers else 0.0
        btype = "manufacturer"
        if "restaurant" in q_lower:
            btype = "restaurant"
        elif "service" in q_lower:
            btype = "service_provider"
        elif "trader" in q_lower:
            btype = "trader"
        if turnover > 0:
            res = composition_tax(turnover=turnover, business_type=btype)
            return {
                "tool_name": "composition_tax",
                "inputs": {"turnover": turnover, "business_type": btype},
                "outputs": res,
                "explanation": res["explanation"]
            }

    # 4. GST split check
    if "split" in q_lower or "breakdown" in q_lower or ("cgst" in q_lower and "sgst" in q_lower and "igst" in q_lower):
        numbers = [float(n.replace(',', '')) for n in re.findall(r'\b\d+(?:,\d+)*(?:\.\d+)?\b', query)]
        rate_match = re.search(r'(\d+(?:\.\d+)?)\s*%', q_lower)
        rate = float(rate_match.group(1)) if rate_match else 18.0
        amount = 0.0
        for num in numbers:
            if num != rate and num > amount:
                amount = num
        if amount > 0:
            is_inter = "inter-state" in q_lower or "interstate" in q_lower or "igst" in q_lower and "cgst" not in q_lower
            is_incl = "inclusive" in q_lower
            res = gst_split(amount=amount, rate=rate, is_interstate=is_inter, is_tax_inclusive=is_incl)
            return {
                "tool_name": "gst_split",
                "inputs": {"amount": amount, "rate": rate, "is_interstate": is_inter, "is_tax_inclusive": is_incl},
                "outputs": res,
                "explanation": res["explanation"]
            }

    return None
