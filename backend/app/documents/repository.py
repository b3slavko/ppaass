from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.documents.models import DocumentRecord, DocumentVersionRecord


class SqlAlchemyDocumentRepository:
    """PostgreSQL-ready repository; SQLite is used for isolated tests."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_source(self, project_id: str, source_key: str) -> DocumentRecord | None:
        return self.session.scalar(
            select(DocumentRecord).where(
                DocumentRecord.project_id == project_id,
                DocumentRecord.source_key == source_key,
            ).with_for_update()
        )

    def get_document(self, document_id: str) -> DocumentRecord | None:
        return self.session.get(DocumentRecord, document_id)

    def get_version(self, version_id: str) -> DocumentVersionRecord | None:
        return self.session.get(DocumentVersionRecord, version_id)

    def create_document(self, project_id: str, source_key: str, filename: str) -> DocumentRecord:
        record = DocumentRecord(project_id=project_id, source_key=source_key, filename=filename)
        self.session.add(record)
        self.session.flush()
        return record

    def create_version(self, **values) -> DocumentVersionRecord:
        record = DocumentVersionRecord(**values)
        self.session.add(record)
        self.session.flush()
        return record

    def list_versions(self, document_id: str) -> list[DocumentVersionRecord]:
        return list(
            self.session.scalars(
                select(DocumentVersionRecord)
                .where(DocumentVersionRecord.document_id == document_id)
                .order_by(DocumentVersionRecord.version_number)
            )
        )

    def list_documents(self, project_id: str) -> list[DocumentRecord]:
        return list(self.session.scalars(
            select(DocumentRecord).where(DocumentRecord.project_id == project_id)
            .options(selectinload(DocumentRecord.versions))
            .order_by(DocumentRecord.filename, DocumentRecord.id)
        ))
