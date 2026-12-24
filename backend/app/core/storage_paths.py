
from pathlib import Path


# Backend directory: E:\MediIntel\backend
BASE_DIR = Path(__file__).resolve().parents[2]

# Standard storage location for new documents.
STORAGE_DIR = BASE_DIR / "storage" / "documents"

# Approved legacy locations.
LEGACY_STORAGE_DIRS = [
    BASE_DIR / "sample-data",
    BASE_DIR / "synthetic" / "test",
]


def resolve_stored_document_path(stored_path: str) -> Path:
    """
    Resolve a database document path and ensure it stays inside
    an approved storage directory.

    Supports backend-relative paths and approved absolute legacy paths.
    The physical file does not need to exist.
    """
    if not stored_path or not stored_path.strip():
        raise ValueError("Document storage path is empty.")

    raw_path = Path(stored_path)

    if raw_path.is_absolute():
        file_path = raw_path.resolve()
    else:
        file_path = (BASE_DIR / raw_path).resolve()

    allowed_roots = [
        STORAGE_DIR.resolve(),
        *(directory.resolve() for directory in LEGACY_STORAGE_DIRS),
    ]

    is_allowed = any(
        file_path != root and file_path.is_relative_to(root)
        for root in allowed_roots
    )

    if not is_allowed:
        raise ValueError("Invalid document storage path.")

    return file_path


def get_new_document_path(user_id: int, filename: str) -> tuple[Path, str]:
    """
    Create a user-specific storage path and return:
    (absolute_path, backend-relative database path).
    """
    user_storage = STORAGE_DIR / str(user_id)
    user_storage.mkdir(parents=True, exist_ok=True)

    file_path = user_storage / filename
    relative_path = file_path.relative_to(BASE_DIR).as_posix()

    return file_path, relative_path
