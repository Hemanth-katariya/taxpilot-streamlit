import os
import sys
import uuid
import logging

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import streamlit as st
import requests

# Configure page metadata and layout
st.set_page_config(
    page_title="TaxPilot AI — Indian GST Assistant",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session State
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = "session-" + str(uuid.uuid4())[:8]

if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar Configuration
st.sidebar.title("🛡️ TaxPilot AI")
st.sidebar.caption("Agentic LangGraph RAG Assistant over Indian GST Law")

# Execution Engine Selection (Critical for Streamlit Community Cloud vs Local)
execution_mode = st.sidebar.radio(
    "⚙️ Execution Engine",
    options=["🚀 Embedded Python Engine (Cloud / Serverless)", "🌐 REST API Server (http://localhost:8000)"],
    index=0,
    help="Select 'Embedded Python Engine' when deploying on Streamlit Community Cloud without a separate Uvicorn server."
)

API_BASE_URL = "http://localhost:8000"
if execution_mode.startswith("🌐"):
    API_BASE_URL = st.sidebar.text_input("Backend API Base URL", "http://localhost:8000")

# Check/Initialize Embedded Engine or REST API Status
@st.cache_resource
def init_embedded_engine():
    """Initializes local SQLite database and auto-ingests sample docs when running embedded on Streamlit Cloud."""
    from app.db import init_db, SessionLocal
    from app.services.ingestion_service import IngestionService
    from app.models.database import DocumentChunk

    init_db()
    db = SessionLocal()
    try:
        count = db.query(DocumentChunk).count()
        if count == 0 and os.path.exists("sample_docs"):
            IngestionService.ingest_directory(db, "sample_docs")
    except Exception as e:
        logging.getLogger(__name__).warning(f"Embedded setup issue: {e}")
    finally:
        db.close()
    return True

if execution_mode.startswith("🚀"):
    with st.sidebar.status("Setting up Embedded LangGraph Engine...", expanded=False) as status:
        init_embedded_engine()
        status.update(label="🟢 Embedded Engine Ready", state="complete")
else:
    try:
        health_res = requests.get(f"{API_BASE_URL}/health", timeout=3)
        if health_res.status_code == 200:
            st.sidebar.success("🟢 Connected to FastAPI Backend")
    except Exception:
        st.sidebar.error("🔴 FastAPI Backend Offline (Ensure Uvicorn is running on port 8000)")

if st.sidebar.button("🔄 Clear & Reset Session Memory"):
    st.session_state.conversation_id = "session-" + str(uuid.uuid4())[:8]
    st.session_state.messages = []
    st.sidebar.success("Session reset! Checkpointer memory cleared.")

st.sidebar.markdown(f"**Session ID:** `{st.session_state.conversation_id}`")

# Helper function to execute query (Embedded vs REST)
def run_ask_query(query: str, conv_id: str) -> dict:
    if execution_mode.startswith("🚀"):
        from app.db import SessionLocal
        from app.agent.graph import agent_graph
        from app.services.llm import llm_service
        from app.models.schemas import StatuteVerificationDTO, ComplianceRiskFlagDTO

        db = SessionLocal()
        try:
            initial_state = {
                "query": query,
                "conversation_id": conv_id,
                "is_statute_verification": False,
                "claim_to_verify": None,
            }
            config = {"configurable": {"thread_id": conv_id, "db": db}}
            final_state = agent_graph.invoke(initial_state, config=config)

            tool_output = final_state.get("tool_output")
            calc_dto = llm_service._format_tool_dto(tool_output) if tool_output else None

            ver_dict = final_state.get("verification_result")
            ver_dto = StatuteVerificationDTO.model_validate(ver_dict).model_dump() if ver_dict else None

            raw_flags = final_state.get("compliance_risk_flags") or []
            compliance_flags = [ComplianceRiskFlagDTO.model_validate(f).model_dump() for f in raw_flags]

            return {
                "answer": final_state.get("answer", ""),
                "domain": final_state.get("domain", "Returns"),
                "conversation_id": conv_id,
                "is_followup_required": final_state.get("is_followup_required", False),
                "followup_question": final_state.get("followup_question"),
                "citations": [c.model_dump() if hasattr(c, "model_dump") else c for c in (final_state.get("citations") or [])],
                "amendment_status_flags": [a.model_dump() if hasattr(a, "model_dump") else a for a in (final_state.get("amendment_flags") or [])],
                "calculation_details": calc_dto.model_dump() if calc_dto else None,
                "confidence_score": final_state.get("confidence_score", 0.0),
                "low_confidence_explicit_note": final_state.get("low_confidence_explicit_note"),
                "statute_verification": ver_dto,
                "compliance_risk_flags": compliance_flags
            }
        finally:
            db.close()
    else:
        res = requests.post(
            f"{API_BASE_URL}/ask",
            json={"query": query, "conversation_id": conv_id}
        )
        if not res.ok:
            raise Exception(f"API Error {res.status_code}: {res.text}")
        return res.json()

def run_verify_statute(query: str, claim_to_verify: str, conv_id: str) -> dict:
    if execution_mode.startswith("🚀"):
        from app.db import SessionLocal
        from app.agent.graph import agent_graph
        from app.models.schemas import StatuteVerificationDTO, ComplianceRiskFlagDTO

        db = SessionLocal()
        try:
            initial_state = {
                "query": query,
                "conversation_id": conv_id,
                "is_statute_verification": True,
                "claim_to_verify": claim_to_verify or query,
            }
            config = {"configurable": {"thread_id": conv_id, "db": db}}
            final_state = agent_graph.invoke(initial_state, config=config)

            ver_dict = final_state.get("verification_result")
            if not ver_dict:
                raise Exception("Statute verification failed to generate structured result.")

            ver_dto = StatuteVerificationDTO.model_validate(ver_dict).model_dump()
            raw_flags = final_state.get("compliance_risk_flags") or []
            compliance_flags = [ComplianceRiskFlagDTO.model_validate(f).model_dump() for f in raw_flags]

            return {
                "domain": "Statute Verification",
                "conversation_id": conv_id,
                "verification_result": ver_dto,
                "citations": [c.model_dump() if hasattr(c, "model_dump") else c for c in (final_state.get("citations") or [])],
                "amendment_status_flags": [a.model_dump() if hasattr(a, "model_dump") else a for a in (final_state.get("amendment_flags") or [])],
                "compliance_risk_flags": compliance_flags
            }
        finally:
            db.close()
    else:
        res = requests.post(
            f"{API_BASE_URL}/verify",
            json={"query": query, "claim_to_verify": claim_to_verify, "conversation_id": conv_id}
        )
        if not res.ok:
            raise Exception(f"API Error {res.status_code}: {res.text}")
        return res.json()


# Main Tabs for the two views
tab1, tab2 = st.tabs(["💬 Consultation Q&A", "⚖️ Statute Verification Mode"])

# TAB 1: Chat-Style Consultation Q&A
with tab1:
    st.header("💬 Consultation & Tax Calculator Q&A")
    st.caption("Ask general legal queries, perform deterministic tax/late fee calculations, or check eligibility.")

    # Render previous messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            # Display inline details if response is attached
            if "response" in msg and msg["response"]:
                res = msg["response"]
                # Citations Expander
                if res.get("citations"):
                    with st.expander(f"📚 View Citations ({len(res['citations'])})"):
                        for cit in res["citations"]:
                            st.markdown(f"**{cit['section_number']}** ({cit['source_type']}) - *Status: {cit['status']}*")
                            if cit.get("title"):
                                st.caption(cit["title"])
                            if cit.get("superseded_by"):
                                st.warning(f"↳ Superseded by: {cit['superseded_by']}")

                # Calculations Expander
                if res.get("calculation_details"):
                    calc = res["calculation_details"]
                    with st.expander("🧮 View Deterministic Calculation Details"):
                        st.markdown(f"**Tool executed:** `{calc['tool_name']}`")
                        st.write(calc["explanation"])
                        st.json(calc["outputs"])

                # Compliance Flags
                if res.get("compliance_risk_flags"):
                    for flag in res["compliance_risk_flags"]:
                        st.error(f"⚠️ **{flag['title']} ({flag['severity']} RISK)**: {flag['description']}")

    # Check if last bot message was a follow-up request
    last_msg = st.session_state.messages[-1] if st.session_state.messages else None
    if last_msg and last_msg["role"] == "assistant" and last_msg.get("is_followup"):
        followup_q = last_msg.get("followup_question")
        st.info(f"**Required Facts Needed:** {followup_q}")
        followup_input = st.text_input("Provide the requested information above:", key="followup_input_field")
        if st.button("Submit Missing Facts"):
            if followup_input.strip():
                st.session_state.messages.append({"role": "user", "content": followup_input})
                with st.spinner("Processing follow-up facts..."):
                    try:
                        res = run_ask_query(followup_input, st.session_state.conversation_id)
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": res["answer"],
                            "response": res,
                            "is_followup": res.get("is_followup_required", False),
                            "followup_question": res.get("followup_question")
                        })
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to process query: {e}")
    else:
        # Regular user query input
        user_query = st.chat_input("Ask a GST question (e.g., 'Calculate late fee for 10 days delay on Rs 15000')")
        if user_query:
            st.session_state.messages.append({"role": "user", "content": user_query})
            with st.chat_message("user"):
                st.markdown(user_query)

            with st.chat_message("assistant"):
                with st.spinner("Analyzing GST provisions & calculating..."):
                    try:
                        res = run_ask_query(user_query, st.session_state.conversation_id)
                        st.markdown(res["answer"])
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": res["answer"],
                            "response": res,
                            "is_followup": res.get("is_followup_required", False),
                            "followup_question": res.get("followup_question")
                        })
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to process query: {e}")

# TAB 2: Statute Verification Mode
with tab2:
    st.header("⚖️ Statute Verification View")
    st.caption("Bypasses generic RAG synthesis. Binds directly to statutory provisions to verify specific legal claims.")

    st.markdown("**One-Click Benchmark Claims:**")
    col1, col2, col3 = st.columns(3)
    c1 = "consultant says Section 16(4) allows ITC claim till December of the following year"
    c2 = "Section 47 imposes an uncapped late fee of Rs 100 per day without turnover limit"
    c3 = "simple interest under Section 50(1) on delayed payment is 18% per annum"

    preset_claim = None
    if col1.button("Verify ITC 16(4) Cutoff"):
        preset_claim = c1
    if col2.button("Verify Uncapped Late Fees"):
        preset_claim = c2
    if col3.button("Verify 18% Simple Interest"):
        preset_claim = c3

    claim_to_check = st.text_area(
        "Enter claim or section reference to verify:",
        value=preset_claim if preset_claim else "",
        placeholder="e.g. Consultant says Section 16(4) allows ITC claim till November..."
    )

    if st.button("Run Verification Audit", type="primary"):
        if claim_to_check.strip():
            with st.spinner("Auditing statute database & tracing amendment chain..."):
                try:
                    res = run_verify_statute(
                        f"Verify claim: {claim_to_check}",
                        claim_to_check,
                        st.session_state.conversation_id
                    )
                    
                    v_res = res.get("verification_result", {})
                    verdict = v_res.get("verification_status", "false").lower()

                    # Verdict Banner rendering
                    if verdict == "true":
                        st.success("🟢 **VERDICT: TRUE (ACCURATE CLAIM)**")
                    elif verdict == "false":
                        st.error("🔴 **VERDICT: FALSE (STATUTORY MISMATCH / SUPERSEDED LAW)**")
                    else:
                        st.warning("🟡 **VERDICT: PARTIALLY TRUE / CONDITIONAL**")

                    st.markdown("### Grounded Statutory Analysis")
                    st.write(v_res.get("explanation", ""))

                    col_left, col_right = st.columns(2)
                    
                    with col_left:
                        st.markdown("### Active Statutory Text (In Force)")
                        st.code(v_res.get("current_governing_text", ""), language="text")

                    with col_right:
                        st.markdown("### Amendment History & Currency Notes")
                        flags = res.get("amendment_status_flags", [])
                        if flags:
                            for flag in flags:
                                st.warning(f"⚠️ **Superseded Reference detected**: {flag['note']}")
                        else:
                            st.info("No superseded statutory references flagged. The referenced text is in force.")
                            
                        cits = res.get("citations", [])
                        if cits:
                            st.markdown("**Surfaced Citations:**")
                            for cit in cits:
                                st.caption(f"- **{cit['section_number']}** ({cit['source_type']}) Status: {cit['status']}")
                except Exception as e:
                    st.error(f"Verification execution failed: {e}")
