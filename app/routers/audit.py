from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import require_permission
from ..models import User
from ..schemas import AuditOut
from ..services.audit_service import list_audit_logs

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("/", response_model=list[AuditOut])
def get_audit_logs(limit: int = 100, db: Session = Depends(get_db),
                   _: User = Depends(require_permission("view_audit"))):
    return list_audit_logs(db, limit)