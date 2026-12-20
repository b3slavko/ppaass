from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


class DocumentBase(DeclarativeBase):
    pass


class DocumentRecord(DocumentBase):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("project_id", "source_key", name="uq_document_project_source"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    project_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    source_key: Mapped[str] = mapped_column(String(512), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    versions: Mapped[list["DocumentVersionRecord"]] = relationship(back_populates="document")


class DocumentVersionRecord(DocumentBase):
    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "checksum_sha256", name="uq_document_version_checksum"),
        UniqueConstraint("document_id", "version_number", name="uq_document_version_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    byte_length: Mapped[int] = mapped_column(Integer, nullable=False)
    binary_ref: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    document: Mapped[DocumentRecord] = relationship(back_populates="versions")


@event.listens_for(Session, "before_flush")
def prevent_document_version_mutation(session, flush_context, instances):
    if any(isinstance(record, DocumentVersionRecord) for record in session.dirty):
        raise ValueError("Document version records are immutable; create a new version")
