import pytest
from app.tools.tax_calculators import (
    gst_split,
    late_fee,
    interest,
    composition_tax,
    execute_tool_if_needed
)

def test_gst_split_intrastate_exclusive():
    res = gst_split(amount=10000.0, rate=18.0, is_interstate=False, is_tax_inclusive=False)
    assert res["taxable_value"] == 10000.0
    assert res["cgst"] == 900.0
    assert res["sgst"] == 900.0
    assert res["igst"] == 0.0
    assert res["total_amount"] == 11800.0

def test_gst_split_interstate_exclusive():
    res = gst_split(amount=10000.0, rate=18.0, is_interstate=True, is_tax_inclusive=False)
    assert res["taxable_value"] == 10000.0
    assert res["cgst"] == 0.0
    assert res["sgst"] == 0.0
    assert res["igst"] == 1800.0
    assert res["total_amount"] == 11800.0

def test_gst_split_intrastate_inclusive():
    res = gst_split(amount=11800.0, rate=18.0, is_interstate=False, is_tax_inclusive=True)
    assert round(res["taxable_value"], 2) == 10000.0
    assert round(res["cgst"], 2) == 900.0
    assert round(res["sgst"], 2) == 900.0
    assert res["igst"] == 0.0
    assert round(res["total_amount"], 2) == 11800.0

def test_late_fee_regular_return():
    # 10 days late, regular return (Rs 50/day = 25 CGST + 25 SGST)
    res = late_fee(days_late=10, tax_amount=5000.0, is_nil_return=False)
    assert res["cgst_late_fee"] == 250.0
    assert res["sgst_late_fee"] == 250.0
    assert res["total_late_fee"] == 500.0
    assert res["days_late"] == 10

def test_late_fee_nil_return():
    # 10 days late, Nil return (Rs 20/day = 10 CGST + 10 SGST)
    res = late_fee(days_late=10, tax_amount=0.0, is_nil_return=True)
    assert res["cgst_late_fee"] == 100.0
    assert res["sgst_late_fee"] == 100.0
    assert res["total_late_fee"] == 200.0

def test_late_fee_with_turnover_cap():
    # 100 days late on regular return = uncapped 5000 (2500+2500).
    # If AATO <= 1.5 Cr (e.g. 1,00,00,000), cap under Notif 19/2021 is Rs 2000 (1000 CGST + 1000 SGST)
    res = late_fee(days_late=100, tax_amount=5000.0, is_nil_return=False, annual_turnover=10000000.0)
    assert res["cgst_late_fee"] == 1000.0
    assert res["sgst_late_fee"] == 1000.0
    assert res["total_late_fee"] == 2000.0
    assert "capped" in res["explanation"].lower()

def test_interest_calculation():
    # Rs 1,00,000 for 73 days at 18% p.a. -> (100000 * 18 * 73) / 36500 = 3600.0
    res = interest(tax_amount=100000.0, days_late=73, rate=18.0)
    assert round(res["interest_amount"], 2) == 3600.0
    assert res["tax_amount"] == 100000.0
    assert res["days_late"] == 73
    assert res["rate"] == 18.0

def test_composition_tax_manufacturer():
    # 1% total (0.5% CGST + 0.5% SGST)
    res = composition_tax(turnover=1000000.0, business_type="manufacturer")
    assert res["cgst"] == 5000.0
    assert res["sgst"] == 5000.0
    assert res["total_tax"] == 10000.0

def test_composition_tax_restaurant():
    # 5% total (2.5% CGST + 2.5% SGST)
    res = composition_tax(turnover=1000000.0, business_type="restaurant")
    assert res["cgst"] == 25000.0
    assert res["sgst"] == 25000.0
    assert res["total_tax"] == 50000.0

def test_composition_tax_service_provider():
    # 6% total (3% CGST + 3% SGST)
    res = composition_tax(turnover=1000000.0, business_type="service_provider")
    assert res["cgst"] == 30000.0
    assert res["sgst"] == 30000.0
    assert res["total_tax"] == 60000.0

def test_execute_tool_if_needed_late_fee():
    query = "Calculate late fee for 15 days delay on a GST liability of Rs 10000 under Section 47"
    res = execute_tool_if_needed(query)
    assert res is not None
    assert res["tool_name"] == "late_fee"
    assert res["outputs"]["days_late"] == 15
    assert res["outputs"]["total_late_fee"] == 750.0  # 15 * 50

def test_execute_tool_if_needed_interest():
    query = "What is the simple interest under Section 50 for Rs 100000 delayed by 73 days at 18% rate?"
    res = execute_tool_if_needed(query)
    assert res is not None
    assert res["tool_name"] == "interest"
    assert round(res["outputs"]["interest_amount"], 2) == 3600.0

def test_execute_tool_if_needed_composition():
    query = "Calculate composition scheme liability for a restaurant with turnover of Rs 2000000"
    res = execute_tool_if_needed(query)
    assert res is not None
    assert res["tool_name"] == "composition_tax"
    assert res["outputs"]["total_tax"] == 100000.0  # 5% of 2000000
