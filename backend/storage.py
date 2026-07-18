"""
storage.py — Local file storage service.
Interface contract:
    save_file(file_bytes, filename) -> (file_id, file_path)
    get_file(file_id) -> bytes | None
    delete_file(file_id) -> bool

To switch to S3/Supabase Storage: implement the same interface
in s3_storage.py and change the import in main.py.
"""

import os
import shutil
import uuid
from pathlib import Path

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

class LocalStorageService:
    def save_file(self, file_bytes: bytes, filename: str) -> tuple[str, str]:
        """Save bytes to disk and return (file_id, absolute_path)."""
        file_id = str(uuid.uuid4())
        # Sanitise filename
        safe_name = "".join(c for c in filename if c.isalnum() or c in "._- ").strip()
        dest = UPLOAD_DIR / f"{file_id}_{safe_name}"
        dest.write_bytes(file_bytes)
        return file_id, str(dest)

    def get_file(self, file_path: str) -> bytes | None:
        p = Path(file_path)
        return p.read_bytes() if p.exists() else None

    def delete_file(self, file_path: str) -> bool:
        p = Path(file_path)
        if p.exists():
            p.unlink()
            return True
        return False

def get_storage_service():
    """
    Returns the active storage service.
    To use S3:
        from s3_storage import S3StorageService
        return S3StorageService(bucket=os.getenv("S3_BUCKET"))
    """
    return LocalStorageService()

storage_service = get_storage_service()
