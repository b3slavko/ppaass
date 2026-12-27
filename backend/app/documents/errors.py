class DocumentPipelineError(Exception):
    """Base error with a stable machine-readable code."""
    code = "DOCUMENT_PIPELINE_ERROR"


class InvalidDocument(DocumentPipelineError):
    code = "INVALID_DOCUMENT"


class UnsupportedDocument(DocumentPipelineError):
    code = "UNSUPPORTED_DOCUMENT"


class ExtractionFailed(DocumentPipelineError):
    code = "EXTRACTION_FAILED"


class StorageFailure(DocumentPipelineError):
    code = "STORAGE_FAILURE"


class IntegrityFailure(DocumentPipelineError):
    code = "INTEGRITY_FAILURE"


class DocumentNotFound(DocumentPipelineError):
    code = "DOCUMENT_NOT_FOUND"


class DocumentConflict(DocumentPipelineError):
    code = "DOCUMENT_CONFLICT"
