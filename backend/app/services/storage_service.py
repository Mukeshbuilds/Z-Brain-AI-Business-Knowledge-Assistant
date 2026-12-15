from app.config import get_settings
from app.database import get_supabase_admin

settings = get_settings()


def download_from_storage(storage_path: str) -> bytes:
    sb = get_supabase_admin()
    return sb.storage.from_(settings.STORAGE_BUCKET).download(storage_path)


def upload_to_storage(storage_path: str, content: bytes, content_type: str) -> None:
    sb = get_supabase_admin()
    sb.storage.from_(settings.STORAGE_BUCKET).upload(
        path=storage_path,
        file=content,
        file_options={"content-type": content_type, "upsert": "false"},
    )


def delete_from_storage(storage_path: str) -> None:
    sb = get_supabase_admin()
    sb.storage.from_(settings.STORAGE_BUCKET).remove([storage_path])
