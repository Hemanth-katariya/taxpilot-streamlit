from sqlalchemy import Column, Integer, String, Text, JSON, DateTime
from sqlalchemy.orm import declarative_base
from datetime import datetime, timezone
import uuid

Base = declarative_base()

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    chunk_id = Column(String, unique=True, index=True, nullable=False)
    source_type = Column(String, index=True, nullable=False)  # Act, Rule, Notification, Circular
    section_number = Column(String, index=True, nullable=False)  # e.g., Section 50, Rule 61
    title = Column(String, nullable=True)
    content = Column(Text, nullable=False)
    effective_date = Column(String, nullable=True)  # YYYY-MM-DD format or legal string format
    status = Column(String, index=True, nullable=False, default="in_force")  # in_force, amended, superseded
    superseded_by = Column(String, nullable=True)  # references chunk_id of replacement provision
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
