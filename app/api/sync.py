import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.sync import SyncRequest, SyncStatus
from app.services import account_service, sync_service

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.post("/{account_id}", response_model=SyncStatus)
async def trigger_sync(
    account_id: int,
    data: SyncRequest | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    account = account_service.get_account(db, account_id)
    if not account or account.user_id != user.id:
        raise HTTPException(404, "Account not found")

    current = sync_service.get_sync_status(account_id)
    if current.status == "running":
        raise HTTPException(409, "Sync already running")

    asyncio.get_event_loop().run_in_executor(
        None, sync_service.sync_account_full, account_id
    )

    return SyncStatus(account_id=account_id, status="running")


@router.get("/{account_id}/status", response_model=SyncStatus)
def get_sync_status(
    account_id: int,
    user: User = Depends(get_current_user),
):
    state = sync_service.get_sync_status(account_id)
    return SyncStatus(
        account_id=account_id,
        status=state.status,
        progress=state.progress,
        current_folder=state.current_folder,
        emails_processed=state.emails_processed,
        errors=state.errors,
    )


@router.get("/{account_id}/stream")
async def sync_stream(
    account_id: int,
    user: User = Depends(get_current_user),
):
    async def event_generator():
        while True:
            state = sync_service.get_sync_status(account_id)
            data = json.dumps({
                "status": state.status,
                "progress": state.progress,
                "current_folder": state.current_folder,
                "emails_processed": state.emails_processed,
                "errors": state.errors,
            })
            yield f"data: {data}\n\n"

            if state.status in ("done", "error", "idle"):
                break
            await asyncio.sleep(1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
