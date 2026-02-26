import os
import hashlib
from pathlib import Path

# Local storage paths acting as our Data Plane (simulating an Object Store like MinIO)
STORAGE_ROOT = Path(os.getenv("STORAGE_ROOT", "d:/Work/Govt/audiobook_pipeline/storage/artifacts"))

def get_chunk_path(book_id: str, chapter_id: str, chunk_id: str, step_label: str, extension: str, version: int = 1) -> Path:
    """
    Generate deterministic, versioned file paths.
    Using step_label to easily identify the file content (e.g. 'raw', 'ocr', 'clean', 'ssml', 'audio')
    """
    dir_path = STORAGE_ROOT / book_id / chapter_id
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path / f"{chunk_id}_{step_label}_v{version}.{extension}"

def calculate_checksum(file_path: Path) -> str:
    """Calculate SHA-256 checksum for provenance and idempotent integrity."""
    if not file_path.exists():
        return ""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()
