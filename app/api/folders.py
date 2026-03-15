from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.folder import Folder
from app.models.user import User
from app.schemas.folder import FolderResponse
from app.services.email_service import get_folder_counts

router = APIRouter(prefix="/api/accounts/{account_id}/folders", tags=["folders"])


@router.get("", response_model=list[FolderResponse])
def list_folders(
    account_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    folders = db.query(Folder).filter(Folder.account_id == account_id).all()
    result = []
    for f in folders:
        unread, total = get_folder_counts(db, f.id)
        result.append(
            FolderResponse(
                id=f.id,
                folder_name=f.folder_name,
                imap_path=f.imap_path,
                parent_id=f.parent_id,
                account_id=f.account_id,
                email_count=total,
                unread_count=unread,
            )
        )
    return result
