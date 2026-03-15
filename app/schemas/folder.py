from pydantic import BaseModel


class FolderResponse(BaseModel):
    id: int
    folder_name: str
    imap_path: str
    parent_id: int | None
    account_id: int
    email_count: int = 0
    unread_count: int = 0

    model_config = {"from_attributes": True}
