from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.schemas import RetrieveRequest, RetrieveResponse
from app.services.retriever import hybrid_retriever

router = APIRouter(prefix="/retrieve", tags=["retrieval"])

@router.post("", response_model=RetrieveResponse)
def retrieve_provisions(request: RetrieveRequest, db: Session = Depends(get_db)):
    """
    Hybrid retrieval (BM25 + Qdrant Vector Search) merged via Reciprocal Rank Fusion (RRF),
    reranked with Cross-Encoder, and processed through the Amendment/Currency Check resolver.
    If a matched chunk is superseded, surfaces the replacement provision currently in force.
    """
    try:
        results, flags, has_replacements = hybrid_retriever.retrieve_and_rerank(
            query=request.query,
            db=db,
            top_k_final=request.top_k
        )
        return RetrieveResponse(
            query=request.query,
            results=results,
            has_superseded_replacements=has_replacements
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {str(e)}")
