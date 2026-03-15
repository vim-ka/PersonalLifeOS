"""Label/tag management for emails."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.email import Email
from app.models.label import Label
from app.models.user import User

router = APIRouter(prefix="/api/labels", tags=["labels"])


class LabelCreate(BaseModel):
    name: str
    color: str = "#6c8cff"


class LabelResponse(BaseModel):
    id: int
    name: str
    color: str
    model_config = {"from_attributes": True}


@router.get("", response_model=list[LabelResponse])
def list_labels(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Label).filter(Label.user_id == user.id).all()


@router.post("", response_model=LabelResponse, status_code=201)
def create_label(data: LabelCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    label = Label(user_id=user.id, name=data.name, color=data.color)
    db.add(label)
    db.commit()
    db.refresh(label)
    return label


@router.delete("/{label_id}", status_code=204)
def delete_label(label_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    label = db.get(Label, label_id)
    if not label or label.user_id != user.id:
        raise HTTPException(404)
    db.delete(label)
    db.commit()


@router.post("/{label_id}/emails/{email_id}")
def add_label_to_email(
    label_id: int, email_id: int,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    label = db.get(Label, label_id)
    email = db.get(Email, email_id)
    if not label or not email:
        raise HTTPException(404)
    if label not in email.labels:
        email.labels.append(label)
        db.commit()
    return {"ok": True}


@router.delete("/{label_id}/emails/{email_id}")
def remove_label_from_email(
    label_id: int, email_id: int,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    label = db.get(Label, label_id)
    email = db.get(Email, email_id)
    if not label or not email:
        raise HTTPException(404)
    if label in email.labels:
        email.labels.remove(label)
        db.commit()
    return {"ok": True}
