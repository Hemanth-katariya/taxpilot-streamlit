import logging
from langgraph.graph import StateGraph, START, END
from app.agent.state import AgentState
from app.agent.nodes.intent_classifier import classify_intent
from app.agent.nodes.fact_collector import collect_facts
from app.agent.nodes.statute_verifier import verify_statute
from app.agent.nodes.retrieval_synthesis import retrieve_and_synthesize
from app.agent.nodes.compliance_checker import check_compliance_risks
from app.agent.memory import get_checkpointer

logger = logging.getLogger(__name__)

def route_after_classifier(state: AgentState) -> str:
    """
    Routes from IntentClassifier:
    If domain is 'Statute Verification' or is_statute_verification flag is set, route to StatuteVerifier.
    Otherwise, route to FactCollector.
    """
    if state.get("domain") == "Statute Verification" or state.get("is_statute_verification"):
        return "StatuteVerifier"
    return "FactCollector"

def route_after_fact_collector(state: AgentState) -> str:
    """
    Routes from FactCollector:
    If required facts are missing and follow-up is needed, route directly to ComplianceChecker (to attach any relevant flags to the follow-up or skip RAG).
    Otherwise, route to RetrievalSynthesis.
    """
    if state.get("is_followup_required"):
        return "ComplianceChecker"
    return "RetrievalSynthesis"

# Build LangGraph StateGraph
graph_builder = StateGraph(AgentState)

# Add nodes
graph_builder.add_node("IntentClassifier", classify_intent)
graph_builder.add_node("FactCollector", collect_facts)
graph_builder.add_node("StatuteVerifier", verify_statute)
graph_builder.add_node("RetrievalSynthesis", retrieve_and_synthesize)
graph_builder.add_node("ComplianceChecker", check_compliance_risks)

# Add edges & conditional routing
graph_builder.add_edge(START, "IntentClassifier")
graph_builder.add_conditional_edges(
    "IntentClassifier",
    route_after_classifier,
    {
        "StatuteVerifier": "StatuteVerifier",
        "FactCollector": "FactCollector"
    }
)
graph_builder.add_conditional_edges(
    "FactCollector",
    route_after_fact_collector,
    {
        "ComplianceChecker": "ComplianceChecker",
        "RetrievalSynthesis": "RetrievalSynthesis"
    }
)
graph_builder.add_edge("StatuteVerifier", "ComplianceChecker")
graph_builder.add_edge("RetrievalSynthesis", "ComplianceChecker")
graph_builder.add_edge("ComplianceChecker", END)

# Compile graph with checkpointer
checkpointer = get_checkpointer()
agent_graph = graph_builder.compile(checkpointer=checkpointer)

logger.info("LangGraph agent_graph successfully compiled with nodes and checkpointer.")
