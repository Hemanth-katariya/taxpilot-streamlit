import logging
import re
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
from app.models.schemas import RetrievedChunkDTO

logger = logging.getLogger(__name__)

def tokenize(text: str) -> List[str]:
    """
    Simple, robust tokenization by lowercase alphanumeric words.
    """
    return re.findall(r'\b[a-z0-9]+\b', text.lower())

class BM25Store:
    def __init__(self):
        self.chunks: List[Dict[str, Any]] = []
        self.bm25: BM25Okapi | None = None
        self.chunk_map: Dict[str, Dict[str, Any]] = {}

    def index_chunks(self, chunks: List[Dict[str, Any]]):
        if not chunks:
            self.chunks = []
            self.bm25 = None
            self.chunk_map = {}
            return

        self.chunks = chunks
        self.chunk_map = {c["chunk_id"]: c for c in chunks}
        tokenized_corpus = [tokenize(c["content"]) for c in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)
        logger.info(f"BM25 index built over {len(chunks)} chunks")

    def get_chunk_by_id(self, chunk_id: str) -> Dict[str, Any] | None:
        return self.chunk_map.get(chunk_id)

    def search(self, query: str, top_k: int = 10) -> List[RetrievedChunkDTO]:
        if not self.bm25 or not self.chunks:
            return []

        tokenized_query = tokenize(query)
        if not tokenized_query:
            return []

        scores = self.bm25.get_scores(tokenized_query)
        # Sort indices by score descending
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        dtos = []
        max_score = max(scores) if len(scores) > 0 and max(scores) > 0 else 1.0

        for idx in ranked_indices[:top_k]:
            raw_score = float(scores[idx])
            if raw_score <= 0:
                continue
            # Normalize BM25 score to approx [0, 1] range for cleaner comparison/logging
            norm_score = raw_score / max_score
            c = self.chunks[idx]
            dtos.append(RetrievedChunkDTO(
                chunk_id=c.get("chunk_id", ""),
                source_type=c.get("source_type", ""),
                section_number=c.get("section_number", ""),
                title=c.get("title"),
                content=c.get("content", ""),
                effective_date=c.get("effective_date"),
                status=c.get("status", "in_force"),
                superseded_by=c.get("superseded_by"),
                score=norm_score
            ))

        return dtos

# Global instance
bm25_store = BM25Store()
