from pydantic import BaseModel


class SyncRequest(BaseModel):
    folder_id: int | None = None


class SyncStatus(BaseModel):
    account_id: int
    status: str = "idle"  # idle, running, done, error
    progress: float = 0.0
    current_folder: str = ""
    emails_processed: int = 0
    errors: list[str] = []
