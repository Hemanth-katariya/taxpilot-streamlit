import logging
from typing import List, Tuple, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.config import settings
from app.models.schemas import RetrievedChunkDTO, AmendmentStatusDTO
from app.services.vector_store import vector_store
from app.services.bm25_store import bm25_store
from app.services.currency_resolver import CurrencyResolver

logger = logging.getLogger(__name__)

class HybridRetriever:
    def __init__(self, use_memory_reranker: Optional[bool] = None):
        self.reranker_model_name = settings.RERANKER_MODEL_NAME
        self.reranker = None
        self.is_memory = use_memory_reranker if use_memory_reranker is not None else settings.TESTING

    def get_reranker(self):
        if self.reranker is None and not self.is_memory:
            try:
                from sentence_transformers import CrossEncoder
                logger.info(f"Loading cross-encoder reranker model: {self.reranker_model_name}")
                self.reranker = CrossEncoder(self.reranker_model_name)
            except Exception as e:
                logger.warning(f"Could not load cross-encoder '{self.reranker_model_name}': {e}. Falling back to RRF scoring.")
                self.reranker = None
        return self.reranker

    def retrieve_and_rerank(
        self,
        query: str,
        db: Optional[Session] = None,
        top_k_final: Optional[int] = None
    ) -> Tuple[List[RetrievedChunkDTO], List[AmendmentStatusDTO], bool]:
        """
        Execute Hybrid Retrieval (BM25 + Qdrant Vector), Reciprocal Rank Fusion (RRF),
        Cross-Encoder Reranking, and Currency Check Resolution.
        """
        top_k = top_k_final or settings.TOP_K_FINAL
        fetch_k = max(top_k * 2, 10)

        # 1. Fetch sparse BM25 candidates
        bm25_results = bm25_store.search(query, top_k=fetch_k)
        # 2. Fetch dense Vector candidates
        vector_results = vector_store.search(query, top_k=fetch_k)

        # 3. Reciprocal Rank Fusion (RRF)
        rrf_map: Dict[str, Tuple[RetrievedChunkDTO, float]] = {}
        k_rrf = 60.0

        for idx, dto in enumerate(bm25_results):
            score = 1.0 / (k_rrf + idx + 1)
            rrf_map[dto.chunk_id] = (dto, score)

        for idx, dto in enumerate(vector_results):
            score = 1.0 / (k_rrf + idx + 1)
            if dto.chunk_id in rrf_map:
                existing_dto, existing_score = rrf_map[dto.chunk_id]
                rrf_map[dto.chunk_id] = (existing_dto, existing_score + score)
            else:
                rrf_map[dto.chunk_id] = (dto, score)

        merged_candidates = [item[0] for item in rrf_map.values()]
        for item in merged_candidates:
            item.score = rrf_map[item.chunk_id][1]

        # 4. Cross-Encoder Reranking
        reranker_model = self.get_reranker()
        if reranker_model and len(merged_candidates) > 0:
            pairs = [(query, c.content) for c in merged_candidates]
            try:
                logits = reranker_model.predict(pairs)
                for idx, c in enumerate(merged_candidates):
                    # Normalize / attach cross-encoder score
                    c.score = float(logits[idx])
                merged_candidates.sort(key=lambda x: x.score, reverse=True)
            except Exception as e:
                logger.error(f"Error during cross-encoder prediction: {e}. Using RRF sort.")
                merged_candidates.sort(key=lambda x: x.score, reverse=True)
        else:
            # Sort by RRF score or approximate heuristic
            merged_candidates.sort(key=lambda x: x.score, reverse=True)

        top_candidates = merged_candidates[:top_k]

        # 5. Currency & Amendment Resolution (Replace superseded provisions with active law)
        resolved_dtos, flags, has_replacements = CurrencyResolver.resolve_chunks_currency(top_candidates, db)

        return resolved_dtos, flags, has_replacements

# Global instance
hybrid_retriever = HybridRetriever()
