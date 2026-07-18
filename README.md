# TaxPilot AI — Indian GST Agentic RAG Backend (Phase 1 & Phase 2)

**TaxPilot AI** is an agentic Retrieval-Augmented Generation (RAG) assistant designed specifically for Indian GST consultants and tax officers. Built with **LangGraph**, **FastAPI**, **Qdrant**, and **Redis**, it orchestrates specialized agent nodes for domain classification, rule-based fact collection, dedicated statute verification, hybrid retrieval, deterministic tax calculations, and compliance audit flags.

---

## 🏗️ Technology Stack

- **Language**: Python 3.11+
- **Agent Orchestration**: LangGraph (`StateGraph`), `langchain-core`
- **Session Memory**: Redis (`redis:7-alpine`) checkpointer for multi-turn conversations (`MemorySaver` for offline/tests)
- **API Framework**: FastAPI (`uvicorn`)
- **Vector Store**: Qdrant (Local via Docker Compose)
- **Sparse Index**: `rank-bm25` (BM25Okapi)
- **Embeddings**: `sentence-transformers` (`BAAI/bge-small-en-v1.5`)
- **Cross-Encoder Reranker**: `BAAI/bge-reranker-base`
- **Database**: PostgreSQL (with `StaticPool` SQLite in-memory support for testing)
- **LLM Provider**: Anthropic Claude (`claude-sonnet-4-6` / `claude-3-5-sonnet-20241022`) via a single wrapper function
- **Testing**: `pytest` (39 automated tests across 6 suites)

---

## ✨ Key Architectural Highlights (Phase 1 & Phase 2)

1. **LangGraph Agent Workflow (`app/agent/graph.py`)**:
   - **Intent Classifier (`intent_classifier.py`)**: Predictably classifies queries across **11 GST domains** (`Registration`, `ITC`, `Refunds`, `Reverse Charge`, `Composition`, `E-Way Bills`, `Place of Supply`, `Exports/Imports`, `Returns`, `Penalties`, `Statute Verification`).
   - **Fact Collector (`fact_collector.py`)**: Rule-based fact verification per domain before answering. If a required input is missing (e.g., turnover and business category for `Composition`), the agent halts and returns a precise follow-up question instead of guessing (`is_followup_required = True`).
   - **Statute Verifier (`statute_verifier.py`)**: Dedicated high-value mode (`POST /verify`). Takes a section or claim (`"consultant says Section 16(4) allows ITC till December..."`), retrieves the exact current text + amendment history (`superseded_by`), and returns an explicit `StatuteVerificationDTO` (`verification_status: true | false | partially_true`).
   - **Retrieval & Synthesis (`retrieval_synthesis.py`)**: General Q&A node orchestrating deterministic calculation tools (`late_fee`, `interest`, `gst_split`, `composition_tax`), hybrid RRF retrieval (`k=60`), cross-encoder reranking, and grounded synthesis.
   - **Compliance Checker (`compliance_checker.py`)**: Rule-based audit flags attached to responses (`INVALID_HSN_FORMAT`, `ITC_STATUTORY_DEADLINE_RISK`, `INVALID_GSTIN_FORMAT`).

2. **Strict Legal Boundary Chunking (`legal_parser.py`)**: Chunks statutory text by exact Sections, Sub-sections, Rules, and Notifications without mid-clause cuts.
3. **Currency Check & Superseded Law Replacement (`currency_resolver.py`)**: Automatically detects when a retrieved provision has been superseded (e.g., Section 47 old late fee), traverses the `superseded_by` chain up to `max_depth=10` to surface the active governing provision (`Notification No. 19/2021-Central Tax`), and attaches structured warning flags.
4. **Deterministic Calculation Tools (`tax_calculators.py`)**: Numerical tax calculations (`gst_split`, `late_fee`, `interest`, `composition_tax`) are pure deterministic Python functions and are never delegated to LLM hallucination.

---

## 🚀 Quick Start Instructions

### 1. Start Local Infrastructure (Qdrant, PostgreSQL & Redis)
```powershell
docker-compose up -d
```

### 2. Activate Virtual Environment & Install Dependencies
```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run Automated Tests
All **39 tests** (covering legal parser, currency check, hybrid retrieval, deterministic calculators, LangGraph nodes, session checkpointer, and 15 E2E queries) run deterministically:
```powershell
pytest -v tests/
```

### 4. Run the API Server
```powershell
uvicorn app.main:app --reload --port 8000
```
Visit `http://localhost:8000/docs` to test `POST /ask`, `POST /verify`, `POST /ingest`, and `POST /retrieve`.
