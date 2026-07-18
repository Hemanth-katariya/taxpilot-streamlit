import logging
from typing import List, Tuple, Optional
from sqlalchemy.orm import Session
from app.models.database import DocumentChunk
from app.models.schemas import RetrievedChunkDTO, AmendmentStatusDTO
from app.services.bm25_store import bm25_store

logger = logging.getLogger(__name__)

class CurrencyResolver:
    @staticmethod
    def resolve_currency(
        chunk: RetrievedChunkDTO,
        db: Optional[Session] = None
    ) -> Tuple[RetrievedChunkDTO, Optional[AmendmentStatusDTO]]:
        """
        Inspect chunk status. If 'superseded', traverse the superseded_by reference chain
        to locate and surface the governing replacement chunk that is currently 'in_force'.
        """
        if chunk.status.lower() != "superseded":
            return chunk, None

        logger.info(f"Chunk '{chunk.chunk_id}' ({chunk.section_number}) is superseded. Resolving replacement provision...")
        current_id_or_ref = chunk.superseded_by
        original_id = chunk.chunk_id
        original_sec = chunk.section_number
        
        replacement_db_chunk: Optional[DocumentChunk] = None
        visited = set([original_id])
        depth = 0
        max_depth = 10

        while current_id_or_ref and depth < max_depth:
            depth += 1
            if current_id_or_ref in visited:
                break
            visited.add(current_id_or_ref)

            found: Optional[DocumentChunk] = None
            if db:
                # 1. Try exact chunk_id match
                found = db.query(DocumentChunk).filter(DocumentChunk.chunk_id == current_id_or_ref).first()
                # 2. Try section_number match (e.g. "Notification No. 19/2021-Central Tax")
                if not found:
                    found = db.query(DocumentChunk).filter(DocumentChunk.section_number == current_id_or_ref).first()
                # 3. Try partial match in section_number or title
                if not found:
                    found = db.query(DocumentChunk).filter(
                        DocumentChunk.section_number.ilike(f"%{current_id_or_ref}%")
                    ).first()
            else:
                # Fallback to bm25_store memory if db session not passed
                c_dict = bm25_store.get_chunk_by_id(current_id_or_ref)
                if not c_dict:
                    for c in bm25_store.chunks:
                        if c["section_number"] == current_id_or_ref or current_id_or_ref in c["section_number"]:
                            c_dict = c
                            break
                if c_dict:
                    found = DocumentChunk(**c_dict)

            if not found:
                logger.warning(f"Could not locate replacement provision for reference '{current_id_or_ref}'")
                break

            replacement_db_chunk = found
            if found.status.lower() == "in_force":
                # Found the active governing law!
                break
            elif found.status.lower() == "superseded" and found.superseded_by:
                current_id_or_ref = found.superseded_by
            else:
                break

        if replacement_db_chunk and replacement_db_chunk.chunk_id != original_id:
            logger.info(f"Resolved replacement for '{original_id}' -> '{replacement_db_chunk.chunk_id}' ({replacement_db_chunk.section_number})")
            replacement_dto = RetrievedChunkDTO(
                chunk_id=replacement_db_chunk.chunk_id,
                source_type=replacement_db_chunk.source_type,
                section_number=replacement_db_chunk.section_number,
                title=replacement_db_chunk.title,
                content=replacement_db_chunk.content,
                effective_date=replacement_db_chunk.effective_date,
                status=replacement_db_chunk.status,
                superseded_by=replacement_db_chunk.superseded_by,
                score=chunk.score,  # Preserve or inherit rank of matched superseded chunk
                amended_from_chunk_id=original_id,
                currency_status_note=(
                    f"Original matched provision '{original_sec}' ({original_id}) is SUPERSEDED. "
                    f"Surfacing active governing provision '{replacement_db_chunk.section_number}' "
                    f"({replacement_db_chunk.chunk_id}) which is currently IN FORCE."
                )
            )

            flag = AmendmentStatusDTO(
                chunk_id=original_id,
                original_status="superseded",
                replacement_chunk_id=replacement_db_chunk.chunk_id,
                note=(
                    f"Section '{original_sec}' ({original_id}) was superseded by '{replacement_db_chunk.section_number}'. "
                    f"Surfaced replacement governing provision ({replacement_db_chunk.chunk_id})."
                )
            )
            return replacement_dto, flag
        else:
            # If no replacement found or already at tip, attach warning flag
            flag = AmendmentStatusDTO(
                chunk_id=original_id,
                original_status="superseded",
                replacement_chunk_id=None,
                note=f"Section '{original_sec}' ({original_id}) is marked as SUPERSEDED, but replacement provision '{chunk.superseded_by}' could not be resolved in the current index."
            )
            return chunk, flag

    @staticmethod
    def resolve_chunks_currency(
        chunks: List[RetrievedChunkDTO],
        db: Optional[Session] = None
    ) -> Tuple[List[RetrievedChunkDTO], List[AmendmentStatusDTO], bool]:
        """
        Resolve currency across a list of retrieved candidate chunks, replacing superseded
        provisions and generating comprehensive amendment status flags.
        """
        resolved_dtos = []
        flags = []
        has_replacements = False
        seen_ids = set()

        for c in chunks:
            res_dto, flag = CurrencyResolver.resolve_currency(c, db)
            if flag:
                flags.append(flag)
                if flag.replacement_chunk_id:
                    has_replacements = True
            
            # Avoid duplicate chunks if both original and replacement were retrieved
            if res_dto.chunk_id not in seen_ids:
                seen_ids.add(res_dto.chunk_id)
                resolved_dtos.append(res_dto)

        return resolved_dtos, flags, has_replacements
