from pydantic import BaseModel


class RuleCreate(BaseModel):
    name: str
    sender_filter: str | None = None
    subject_filter: str | None = None
    save_path: str
    filename_template: str | None = None
    use_date_folder: bool = False


class RuleUpdate(BaseModel):
    name: str | None = None
    sender_filter: str | None = None
    subject_filter: str | None = None
    save_path: str | None = None
    filename_template: str | None = None
    use_date_folder: bool | None = None


class RuleResponse(BaseModel):
    id: int
    name: str
    sender_filter: str | None
    subject_filter: str | None
    save_path: str
    filename_template: str | None
    use_date_folder: bool
    account_id: int
    files_count: int

    model_config = {"from_attributes": True}
