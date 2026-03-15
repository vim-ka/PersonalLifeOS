from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.rule import RuleCreate, RuleResponse, RuleUpdate
from app.services import rule_service

router = APIRouter(
    prefix="/api/accounts/{account_id}/rules", tags=["rules"]
)


@router.get("", response_model=list[RuleResponse])
def list_rules(
    account_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return rule_service.get_rules(db, account_id)


@router.post("", response_model=RuleResponse, status_code=201)
def create_rule(
    account_id: int,
    data: RuleCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return rule_service.create_rule(db, account_id, data)


@router.put("/{rule_id}", response_model=RuleResponse)
def update_rule(
    account_id: int,
    rule_id: int,
    data: RuleUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rule = rule_service.update_rule(db, rule_id, data)
    if not rule:
        raise HTTPException(404, "Rule not found")
    return rule


@router.delete("/{rule_id}", status_code=204)
def delete_rule(
    account_id: int,
    rule_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not rule_service.delete_rule(db, rule_id):
        raise HTTPException(404, "Rule not found")
