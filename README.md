# TaxPilot AI — Indian GST Full-Stack Agentic RAG System

**TaxPilot AI** is a production-grade full-stack agentic Retrieval-Augmented Generation (RAG) assistant designed specifically for Indian GST consultants and tax officers.

The project is structured into three main phases:
1. **Phase 1: RAG Infrastructure**: Statutory legal chunking, Qdrant/BM25 hybrid retrieval, Reciprocal Rank Fusion (RRF), cross-encoder reranking, currency checking (superseded law routing), and deterministic tax calculators.
2. **Phase 2: Agentic LangGraph Pipeline**: A stateful 5-node pipeline orchestrating intent classification, rule-based missing fact collection, dedicated statute verification audits, RAG synthesis, and compliance checkers.
3. **Phase 3: Frontends & Evaluation Suite**: A minimal, responsive React + Tailwind CSS + TypeScript frontend (consultation Q&A and verification views), a serverless/REST Streamlit application, and a data-backed 15-query evaluation suite.

---

## 🏛️ Technology Stack

- **Backend Agentic Framework**: LangGraph (`StateGraph`), `langchain-core`
- **Session Memory**: Redis (`redis:7-alpine`) checkpointer for multi-turn conversations (`MemorySaver` for offline/tests)
- **API Framework**: FastAPI (`uvicorn`)
- **Frontends**:
  - **React UI**: React 19, Vite, TypeScript, Tailwind CSS v4 (`@tailwindcss/vite`), `lucide-react`
  - **Streamlit UI**: Streamlit 1.35+, Requests (with dual Embedded and REST API execution support)
- **Vector & Sparse Search**: Qdrant, `rank-bm25` (BM25Okapi)
- **Embeddings & Reranker**: `BAAI/bge-small-en-v1.5` and `BAAI/bge-reranker-base`
- **Database**: PostgreSQL (with SQLite in-memory support for E2E tests)
- **LLM Provider**: Anthropic Claude (`claude-3-5-sonnet-20241022`) via wrapper layer
- **Testing**: `pytest` (39 automated tests passing at 100%)

---

## 📊 E2E Evaluation & Benchmark Report
Our 15-query labeled benchmark suite (`scripts/run_evaluation.py`) measures real timing, tokens, and retrieval accuracy:

- **Answer Accuracy**: **100%** (15/15 queries passed)
- **Retrieval Precision@Top-3**: **0.619**
- **Retrieval Recall@Top-3**: **0.786**
- **Query Latency (p50 Median / p95)**: **82.32 ms** / **90.72 ms**
- **Average Cost per Query**: **$0.01408 USD** (Anthropic Claude 3.5 Sonnet pricing)

---

## 🚀 Quick Start Instructions

### 1. Start Local Infrastructure (Qdrant, PostgreSQL & Redis)
Ensure Docker Desktop is running, then launch the containers:
```powershell
docker-compose up -d
```

### 2. Activate Virtual Environment & Install Dependencies
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the FastAPI Backend Server
```powershell
uvicorn app.main:app --reload --port 8000
```
Visit `http://localhost:8000/docs` to test interactive swagger API documentation.

### 4. Start the Frontends (Choose React or Streamlit)

#### Option A: React + Tailwind CSS Web UI
Navigate to the `frontend/` directory, install package dependencies, and run:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. Features a consultation Q&A panel (with inline follow-up answers) and a statute verification audit panel (verdict banners, timeline, and current statutory text).

#### Option B: Streamlit Application
Run the Streamlit application directly from the root folder:
```powershell
streamlit run streamlit_app.py
```
Open `http://localhost:8501`. Features a sidebar config allowing you to run in **🚀 Embedded Python Engine** (recommended for serverless Streamlit Community Cloud hosting) or **🌐 REST API Server** (connecting to local FastAPI port 8000).
