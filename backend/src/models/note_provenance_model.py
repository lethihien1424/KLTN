"""Internal append-only provenance for annotations on newly written notes."""
from sqlalchemy import Column, String, Text, JSON, DateTime, Index, func
from src.core.database import Base


class NoteProvenance(Base):
    __tablename__ = 'note_provenance'
    id = Column(String(32), primary_key=True)
    source_table = Column(String(80), nullable=False)
    source_key = Column(Text, nullable=False)
    field_name = Column(String(80), nullable=False)
    raw_value = Column(Text, nullable=False)
    technical_metadata = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    __table_args__ = (Index('ix_note_provenance_source', 'source_table', 'source_key'),)
