import pytest
import uuid
from app.agent.nodes.intent_classifier import classify_intent
from app.agent.nodes.fact_collector import collect_facts
from app.agent.nodes.compliance_checker import check_compliance_risks
from app.agent.graph import agent_graph

def test_intent_classifier_domains():
    """Verify intent classification across all 11 GST domains."""
    queries_domains = [
        ("What is the registration threshold under Section 22?", "Registration"),
        ("How do I claim input tax credit (ITC) under Section 16?", "ITC"),
        ("What is the process for export refund under Section 54?", "Refunds"),
        ("Which services fall under reverse charge (RCM)?", "Reverse Charge"),
        ("Who is eligible for composition levy under Section 10?", "Composition"),
        ("When is an e-way bill required under Rule 138?", "E-Way Bills"),
        ("Determine the place of supply for inter-state supply of goods.", "Place of Supply"),
        ("What are the customs and zero rated export provisions?", "Exports/Imports"),
        ("When is the due date for filing monthly return Form GSTR-3B under Rule 61?", "Returns"),
        ("Calculate late fee under Section 47 for delay in return filing.", "Penalties"),
        ("Verify claim: consultant says Section 16(4) allows ITC till December.", "Statute Verification")
    ]
    for q, expected_domain in queries_domains:
        state = {"query": q}
        res = classify_intent(state)
        assert res["domain"] == expected_domain

def test_fact_collector_composition_followup():
    """Verify rule-based fact collection blocks and requests turnover/business_type for Composition when missing."""
    state = {
        "query": "I want to opt for composition scheme. Am I eligible and what is my tax liability?",
        "domain": "Composition",
        "history_facts": {}
    }
    res = collect_facts(state)
    assert res["is_followup_required"] is True
    assert "aggregate annual turnover" in res["followup_question"]
    assert "business category" in res["followup_question"]

def test_fact_collector_composition_passes_when_facts_present():
    """Verify fact collection passes cleanly when turnover and business_type are provided."""
    state = {
        "query": "Can a restaurant with annual turnover of Rs 80 lakh opt for composition levy?",
        "domain": "Composition",
        "history_facts": {}
    }
    res = collect_facts(state)
    assert res["is_followup_required"] is False
    assert res["history_facts"]["turnover"] is True
    assert res["history_facts"]["business_type"] is True

def test_compliance_checker_rule_based_flags():
    """Verify that rule-based compliance flags are accurately triggered without LLM judgment."""
    state = {
        "query": "Can I claim ITC under Section 16(4) after November deadline using invoice with HSN code 123 and GSTIN 07AAAAA0000A1Z?",
        "answer": "You cannot claim ITC after November 30th cutoff.",
        "compliance_risk_flags": []
    }
    res = check_compliance_risks(state)
    flags = res["compliance_risk_flags"]
    codes = {f["code"] for f in flags}
    
    assert "INVALID_HSN_FORMAT" in codes
    assert "ITC_STATUTORY_DEADLINE_RISK" in codes
    assert "INVALID_GSTIN_FORMAT" in codes

def test_langgraph_session_memory_persistence():
    """Verify multi-turn session memory where facts provided in turn 1 survive across turns in LangGraph checkpointer."""
    conv_id = f"test-memory-{uuid.uuid4()}"
    
    # Turn 1: User provides turnover and business category
    turn1_state = {
        "query": "I run a restaurant with an annual turnover of Rs 60 lakh.",
        "conversation_id": conv_id
    }
    config = {"configurable": {"thread_id": conv_id}}
    agent_graph.invoke(turn1_state, config=config)
    
    # Turn 2: User asks if they can opt for composition scheme without repeating turnover/business category
    turn2_state = {
        "query": "Can I opt for composition scheme and what is my tax liability?",
        "conversation_id": conv_id
    }
    res2 = agent_graph.invoke(turn2_state, config=config)
    
    # Because facts survived in history_facts checkpoint, follow-up should NOT be blocked
    assert res2.get("is_followup_required", False) is False
