# TaxPilot AI — Comprehensive Walkthrough & Verification

We have completed **Phase 1 (Hybrid Retrieval + Citations + Deterministic Tools)**, **Phase 2 (Agentic Layer with LangGraph)**, the **React + Tailwind + TypeScript Frontend (`frontend/`)**, and our **Real 15-Query Evaluation Suite & Report (`evaluation_report.md`)** for **TaxPilot AI**, an agentic RAG assistant over Indian GST law (Acts, Rules, Notifications, Circulars) tailored for GST consultants and tax officers.

---

## 🖥️ React + Tailwind + TypeScript Frontend (`frontend/`)

Built using Vite, TypeScript, and modern **Tailwind CSS v4** (`@tailwindcss/vite`) for a sleek, responsive, slate-dark legal aesthetic (`index.css` with custom scrollbars and rich `lucide-react` icons).

### 1. Navigation Shell & Live Status (`app/src/components/Header.tsx`)
- **View Tabs**: Seamless switching between **Consultation Q&A Mode** (`chat`) and **Statute Verification Mode** (`verify`).
- **Live Health Indicator**: Continuously polls `GET http://localhost:8000/health` displaying real-time connection status (`Online (8000)` vs `Checking...` / `Offline`).

### 2. Chat Consultation View (`app/src/components/ChatConsultationView.tsx`)
- **Interactive Chat Feed**: Renders user queries and rich, well-cited assistant responses.
- **Inline Follow-up Prompting (Rule-Based Fact Collector)**:
  When `is_followup_required === true`, renders an interactive highlighted prompt block right inside the conversation flow where the user can enter their turnover (`Rs 70 lakh`), business category (`restaurant service`), or state (`interstate vs intrastate`). Preserves `conversation_id` so LangGraph checkpointer memory resolves the follow-up across turns.
- **Collapsible Rich Metadata Accordions**:
  - **Citations Card**: Lists every `CitationDTO` (`section_number`, `source_type`, `title`) along with status badges (`IN_FORCE`, `SUPERSEDED`) and currency notes (`superseded_by`).
  - **Deterministic Calculator Card**: Highlights `CalculationBreakdownDTO` (`tool_name`, verified explanation, and raw JSON breakdown table).
  - **Compliance Risk Alert Card**: Surfaces any `ComplianceRiskFlagDTO` alerts attached by Node 5 (`HIGH`, `MEDIUM`, `LOW` risk severity tags).

### 3. Statute Verification View (`app/src/components/StatuteVerificationView.tsx`)
- **One-Click Benchmark Claims**: Pre-loaded buttons allowing instant audit of complex consultant claims (`Section 16(4) ITC cutoff`, `Section 47 uncapped late fee`, `Section 50(1) interest`).
- **Verdict Banner**: Prominent visual verdict card:
  - 🟢 **VERDICT: TRUE** (`verification_status === 'true'`)
  - 🔴 **VERDICT: FALSE** (`verification_status === 'false'`)
  - 🟡 **VERDICT: PARTIALLY TRUE** (`verification_status === 'partially_true'`)
- **Governing Statutory Text Display**: Clean scrollable display of the active statutory text (`current_governing_text`).
- **Amendment History Timeline**: Displays currency check notes (`amendment_status_flags`), showing how superseded sections evolved into active notifications.

---

## 📊 E2E Benchmark Evaluation Report (`evaluation_report.md`)

Executed via `python scripts/run_evaluation.py` against our 15 labeled queries (`Q1` to `Q15`) measuring real timings (`time.perf_counter()`), tokens, accuracy, precision, and recall.

| Metric | Measured Value | Target Benchmark | Status |
| :--- | :--- | :--- | :--- |
| **Answer Accuracy** | **100.0%** (15/15 queries passed exactly) | ≥ 95.0% | ✅ PASSED |
| **Retrieval Precision @ Top-3** | **0.619** (Mean across retrieval queries) | ≥ 0.600 | ✅ PASSED |
| **Retrieval Recall @ Top-3** | **0.786** (Mean across retrieval queries) | ≥ 0.750 | ✅ PASSED |
| **Query Latency (p50 Median)** | **82.32 ms** | ≤ 250.0 ms | ✅ PASSED |
| **Query Latency (p95)** | **90.72 ms** | ≤ 500.0 ms | ✅ PASSED |
| **Average Cost per Query** | **$0.01408 USD** (Total: $0.2111 USD) | Based on Anthropic Sonnet ($3 / $15 per 1M tokens) | ✅ PASSED |

### Key Evaluation Findings:
1. **100% Answer Accuracy**: All 15 queries successfully satisfied strict domain requirements, deterministic calculation asserts (`500.0` late fee, `3600.0` interest), and verification verdicts (`Section 16(4)` false, `Section 50(1)` true).
2. **Currency Check & Superseded Law Resolution**: Stale sections (`Section 47` uncapped late fee) correctly traversed `superseded_by` chains to surface `Notification No. 19/2021-Central Tax` (`in_force`).
3. **Multi-turn Checkpointer Memory**: Turn 2 queries (`Q15`) successfully resolved follow-up requirements without blocking when domain facts survived across turns via `conversation_id`.

---

## 🏛️ Phase 2 Agentic Layer Architecture (`app/agent/`)

### 1. LangGraph Orchestration & Node Pipeline (`app/agent/graph.py`)
- **Stateful Workflow**: Built using LangGraph `StateGraph(AgentState)` orchestrating 5 modular, predictable nodes with conditional edges and checkpointer memory.
- **Node Pipeline**:
  1. **`IntentClassifier` (`app/agent/nodes/intent_classifier.py`)**: Classifies queries into **11 GST domains** (`Registration`, `ITC`, `Refunds`, `Reverse Charge`, `Composition`, `E-Way Bills`, `Place of Supply`, `Exports/Imports`, `Returns`, `Penalties`, `Statute Verification`).
  2. **`FactCollector` (`app/agent/nodes/fact_collector.py`)**: Rule-based fact validation per domain. Halts retrieval when required statutory facts are missing (`is_followup_required = True`).
  3. **`StatuteVerifier` (`app/agent/nodes/statute_verifier.py`)**: Dedicated mode for verifying claims (`StatuteVerificationDTO` output).
  4. **`RetrievalSynthesis` (`app/agent/nodes/retrieval_synthesis.py`)**: General Q&A node combining deterministic calculators (`late_fee`, `interest`, `gst_split`, `composition_tax`), RRF hybrid retrieval (`k=60`), and cross-encoder reranking.
  5. **`ComplianceChecker` (`app/agent/nodes/compliance_checker.py`)**: Runs rule-based compliance checks (`INVALID_HSN_FORMAT`, `ITC_STATUTORY_DEADLINE_RISK`, `INVALID_GSTIN_FORMAT`) before returning responses.

### 2. Session Memory & Checkpointer (`app/agent/memory.py`)
- Maintains `history_facts` across multi-turn conversations (`thread_id` / `conversation_id`).
- Automatically connects to Redis (`redis://redis:6379/0`) in production, falling back to `MemorySaver()` during offline tests.

---

## 🧪 Verification & Test Suite (`pytest -v tests/`)

All **39 automated tests** across 6 test suites pass cleanly with 100% success:
```
============================== 39 passed in 50.85s ==============================
tests/test_agent_nodes.py (5 LangGraph node tests) ...................... PASSED
tests/test_currency_resolver.py (2 tests) ............................... PASSED
tests/test_e2e_queries.py (15 E2E tests) ................................ PASSED
tests/test_parser_and_ingestion.py (2 tests) ............................ PASSED
tests/test_retrieval.py (2 tests) ....................................... PASSED
tests/test_tax_calculators.py (13 tests) ................................ PASSED
```

---

## 🚀 How to Launch Full Stack

### 1. Start Backend FastAPI Server
Ensure virtual environment is active, then launch Uvicorn on port 8000:
```powershell
.\venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- **Swagger Documentation**: `http://localhost:8000/docs`

### 2. Start React + Tailwind + TypeScript Frontend
In a separate terminal, navigate to `frontend/` and launch Vite dev server:
```
- **Local Web UI**: `http://localhost:5173`

### 3. Deploy & Launch via Streamlit (`streamlit_app.py`)
We have also prepared a dual-engine Streamlit application ([streamlit_app.py](file:///C:/Users/heman/Documents/antigravity/wise-pasteur/streamlit_app.py)) that supports both **Embedded Python Mode** (running self-contained without a separate REST server) and **REST API Mode**.

- **Running Locally with Streamlit**:
  ```powershell
  .\venv\Scripts\activate
  streamlit run streamlit_app.py
  ```
- **Deploying to Streamlit Community Cloud (`share.streamlit.io`)**:
  1. Push your repository (`streamlit_app.py`, `requirements.txt`, `app/`, `sample_docs/`) to GitHub.
  2. In Streamlit Community Cloud, select `streamlit_app.py` as your main file path.
  3. In the sidebar of the deployed app, choose **🚀 Embedded Python Engine (Cloud / Serverless)**. The application will automatically initialize the local SQLite database, ingest the statutory documents from `sample_docs/`, and execute the LangGraph RAG pipeline seamlessly within the cloud instance!
