import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.database import DocumentChunk
from app.services.legal_parser import parse_directory, parse_legal_structure, extract_text_from_file
from app.services.vector_store import vector_store
from app.services.bm25_store import bm25_store

logger = logging.getLogger(__name__)

class IngestionService:
    @staticmethod
    def ingest_directory(db: Session, directory_path: str = "sample_docs") -> Dict[str, Any]:
        logger.info(f"Starting ingestion from directory: {directory_path}")
        chunks = parse_directory(directory_path)
        return IngestionService.process_and_store_chunks(db, chunks)

    @staticmethod
    def ingest_files(db: Session, file_paths: List[str]) -> Dict[str, Any]:
        logger.info(f"Starting ingestion for {len(file_paths)} files")
        chunks = []
        for fp in file_paths:
            text = extract_text_from_file(fp)
            stype = "Book" if ("handbook" in fp.lower() or "book" in fp.lower()) else ("Notification" if "notification" in fp.lower() else ("Rule" if "rule" in fp.lower() else "Act"))
            file_chunks = parse_legal_structure(text, default_source_type=stype)
            chunks.extend(file_chunks)
        return IngestionService.process_and_store_chunks(db, chunks)

    @staticmethod
    def process_and_store_chunks(db: Session, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not chunks:
            return {"status": "success", "chunks_ingested": 0, "details": ["No chunks found"]}

        # 1. Store/update metadata in PostgreSQL
        seen_in_batch = set()
        for c in chunks:
            cid = c["chunk_id"]
            if cid in seen_in_batch:
                continue
            seen_in_batch.add(cid)
            existing = db.query(DocumentChunk).filter(DocumentChunk.chunk_id == cid).first()
            if existing:
                existing.source_type = c["source_type"]
                existing.section_number = c["section_number"]
                existing.title = c.get("title")
                existing.content = c["content"]
                existing.effective_date = c.get("effective_date")
                existing.status = c.get("status", "in_force")
                existing.superseded_by = c.get("superseded_by")
            else:
                db_chunk = DocumentChunk(
                    chunk_id=cid,
                    source_type=c["source_type"],
                    section_number=c["section_number"],
                    title=c.get("title"),
                    content=c["content"],
                    effective_date=c.get("effective_date"),
                    status=c.get("status", "in_force"),
                    superseded_by=c.get("superseded_by")
                )
                db.add(db_chunk)
                db.flush()
        db.commit()

        # 2. Sync all DB chunks to BM25 store and Qdrant
        all_db_chunks = db.query(DocumentChunk).all()
        chunk_dicts = []
        for item in all_db_chunks:
            chunk_dicts.append({
                "chunk_id": item.chunk_id,
                "source_type": item.source_type,
                "section_number": item.section_number,
                "title": item.title,
                "content": item.content,
                "effective_date": item.effective_date,
                "status": item.status,
                "superseded_by": item.superseded_by
            })

        vector_store.upsert_chunks(chunk_dicts)
        bm25_store.index_chunks(chunk_dicts)

        details = [f"Ingested {len(chunks)} chunks across {len(set(c['source_type'] for c in chunks))} source types"]
        return {
            "status": "success",
            "chunks_ingested": len(chunks),
            "details": details
        }
