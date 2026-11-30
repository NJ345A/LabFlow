import logging
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..models import AuditLog

logger = logging.getLogger("labflow.audit")


def record_audit(db: Session, user_id: int | None, action: str, entity_type: str,
                 entity_id: int | None, old_value: str | None = None,
                 new_value: str | None = None) -> AuditLog:
    entry = AuditLog(user_id=user_id, action=action, entity_type=entity_type,
                     entity_id=entity_id, old_value=old_value, new_value=new_value)
    db.add(entry)  # NO commit here, the caller commits
    logger.info("AUDIT user=%s action=%s %s#%s %s -> %s",
                user_id, action, entity_type, entity_id, old_value, new_value)
    return entry


def list_audit_logs(db: Session, limit: int = 100) -> list[AuditLog]:
    return list(db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)))