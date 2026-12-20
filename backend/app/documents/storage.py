import hashlib
import os
import re
import tempfile
from pathlib import Path
from typing import Protocol

from app.documents.errors import IntegrityFailure, StorageFailure

_REF_PATTERN = re.compile(r"^[a-f0-9]{64}$")


class StoragePort(Protocol):
    def put(self, object_ref: str, content: bytes, expected_sha256: str) -> None: ...
    def get(self, object_ref: str, expected_sha256: str) -> bytes: ...


class LocalFileStorageProvider:
    """Filesystem adapter. Paths never cross the provider boundary."""

    def __init__(self, root: Path):
        self.root = root.expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.root.is_dir():
            raise StorageFailure("Configured document storage root is not a directory")

    def _target(self, object_ref: str) -> Path:
        if not _REF_PATTERN.fullmatch(object_ref):
            raise StorageFailure("Invalid opaque binary reference")
        target = (self.root / object_ref[:2] / object_ref[2:]).resolve()
        if not target.is_relative_to(self.root):
            raise StorageFailure("Storage reference escapes configured root")
        return target

    def put(self, object_ref: str, content: bytes, expected_sha256: str) -> None:
        if hashlib.sha256(content).hexdigest() != expected_sha256:
            raise IntegrityFailure("Input checksum does not match expected checksum")
        target = self._target(object_ref)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            existing = target.read_bytes()
            if hashlib.sha256(existing).hexdigest() != expected_sha256:
                raise IntegrityFailure(
                    "Immutable storage object already exists with different bytes"
                )
            return
        temporary_name = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
                temporary_name = temporary.name
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_name, target)
        except OSError as exc:
            if temporary_name:
                Path(temporary_name).unlink(missing_ok=True)
            raise StorageFailure("Unable to persist document bytes") from exc

    def get(self, object_ref: str, expected_sha256: str) -> bytes:
        target = self._target(object_ref)
        try:
            content = target.read_bytes()
        except FileNotFoundError as exc:
            raise StorageFailure("Stored document version does not exist") from exc
        except OSError as exc:
            raise StorageFailure("Unable to read stored document bytes") from exc
        if hashlib.sha256(content).hexdigest() != expected_sha256:
            raise IntegrityFailure("Stored document checksum verification failed")
        return content
