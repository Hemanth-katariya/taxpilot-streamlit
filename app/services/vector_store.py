import logging
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.models.schemas import RetrievedChunkDTO
import uuid

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self, use_memory: Optional[bool] = None):
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.embedding_model_name = settings.EMBEDDING_MODEL_NAME
        self.model = None
        
        is_memory = use_memory if use_memory is not None else settings.TESTING
        if is_memory:
            logger.info("Using in-memory Qdrant client for testing")
            self.client = QdrantClient(":memory:")
        else:
            try:
                self.client = QdrantClient(url=settings.QDRANT_URL)
            except Exception as e:
                logger.warning(f"Failed to connect to Qdrant at {settings.QDRANT_URL}: {e}. Falling back to in-memory Qdrant.")
                self.client = QdrantClient(":memory:")

    def get_model(self) -> SentenceTransformer:
        if self.model is None:
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.model = SentenceTransformer(self.embedding_model_name)
        return self.model

    def ensure_collection(self, vector_size: int = 384):
        if not self.client.collection_exists(self.collection_name):
            logger.info(f"Creating Qdrant collection '{self.collection_name}' with vector size {vector_size}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
            )

    def upsert_chunks(self, chunks: List[Dict[str, Any]]):
        if not chunks:
            return
        
        model = self.get_model()
        texts = [c["content"] for c in chunks]
        embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
        
        vector_size = embeddings.shape[1] if len(embeddings) > 0 else 384
        self.ensure_collection(vector_size=vector_size)

        points = []
        for idx, c in enumerate(chunks):
            # Generate deterministic point UUID from chunk_id
            point_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, c["chunk_id"]))
            points.append(PointStruct(
                id=point_uuid,
                vector=embeddings[idx].tolist(),
                payload=c
            ))

        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
        logger.info(f"Upserted {len(points)} chunks to Qdrant collection '{self.collection_name}'")

    def search(self, query: str, top_k: int = 10) -> List[RetrievedChunkDTO]:
        if not self.client.collection_exists(self.collection_name):
            return []

        model = self.get_model()
        query_vector = model.encode(query, normalize_embeddings=True).tolist()

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=top_k
        )

        dtos = []
        for res in response.points:
            payload = res.payload or {}
            dtos.append(RetrievedChunkDTO(
                chunk_id=payload.get("chunk_id", ""),
                source_type=payload.get("source_type", ""),
                section_number=payload.get("section_number", ""),
                title=payload.get("title"),
                content=payload.get("content", ""),
                effective_date=payload.get("effective_date"),
                status=payload.get("status", "in_force"),
                superseded_by=payload.get("superseded_by"),
                score=float(res.score)
            ))
        return dtos

# Global instance
vector_store = VectorStore()
