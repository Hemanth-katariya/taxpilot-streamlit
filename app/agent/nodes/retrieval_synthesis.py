import logging
from typing import Dict, Any, Optional
from langchain_core.runnables import RunnableConfig
from app.agent.state import AgentState
from app.services.retriever import hybrid_retriever
from app.services.llm import llm_service
from app.tools.tax_calculators import execute_tool_if_needed
from app.db import SessionLocal

logger = logging.getLogger(__name__)

def retrieve_and_synthesize(state: AgentState, config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
    """
    Node 4: Retrieval & Synthesis
    Executes deterministic tax calculation tools (`execute_tool_if_needed`),
    runs hybrid retrieval (`hybrid_retriever`), resolves currency/amendments,
    and calls `llm_service.generate_answer` for grounded synthesis.
    """
    query = state.get("query", "")
    
    # Get database session from LangGraph config or create local session
    db = None
    if config and "configurable" in config and "db" in config["configurable"]:
        db = config["configurable"]["db"]
    
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # Contextual query enrichment for retrieval and tool execution during conversational follow-up turns
        retrieval_query = query
        if state.get("domain") == "Composition":
            retrieval_query = f"composition scheme eligibility turnover threshold restaurant manufacturer trader section 10 {query}"
        elif state.get("domain") == "Registration":
            retrieval_query = f"registration threshold mandatory section 22 section 24 {query}"

        # 1. Check if query requires running a deterministic calculation tool
        tool_output = execute_tool_if_needed(retrieval_query)

        # 2. Run retrieval & currency check resolution
        results, flags, _ = hybrid_retriever.retrieve_and_rerank(
            query=retrieval_query,
            db=db
        )

        # 3. Synthesize answer from retrieved context & tool output
        response = llm_service.generate_answer(
            query=retrieval_query,
            retrieved_chunks=results,
            amendment_flags=flags,
            tool_output=tool_output
        )

        logger.info(f"Retrieval & Synthesis completed. Confidence: {response.confidence_score}")

        return {
            "retrieved_chunks": results,
            "amendment_flags": flags,
            "tool_output": tool_output,
            "answer": response.answer,
            "citations": response.citations,
            "confidence_score": response.confidence_score,
            "low_confidence_explicit_note": response.low_confidence_explicit_note
        }

    finally:
        if close_db and db:
            db.close()
