"""Kritik sistem islemleri icin yapilandirilmis denetim gunlugu (Audit Log)."""

import logging
from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Deque, List, Optional

from app.schemas.auth import AuditAction, AuditEvent

logger = logging.getLogger("app.audit")

_AUDIT_BUFFER: Deque[AuditEvent] = deque(maxlen=1000)
_AUDIT_LOCK = Lock()


def record_audit_event(
    actor_id: str,
    actor_role: str,
    action: AuditAction,
    resource: str,
    outcome: str = "recorded",
    details: Optional[dict] = None,
) -> AuditEvent:
    """Denetim olayini yapilandirilmis JSON olarak loglar ve bellek ici tampona ekler."""
    event = AuditEvent(
        timestamp=datetime.now(timezone.utc),
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource=resource,
        outcome=outcome,
        details=details or {},
    )
    with _AUDIT_LOCK:
        _AUDIT_BUFFER.append(event)

    logger.info(event.model_dump_json())
    return event


def get_audit_events(
    action: Optional[AuditAction] = None,
    limit: int = 100,
) -> List[AuditEvent]:
    """Son denetim kayitlarini (istege bagli aksiyon filtresiyle) dondurur."""
    with _AUDIT_LOCK:
        events = list(_AUDIT_BUFFER)

    if action is not None:
        events = [ev for ev in events if ev.action == action]

    if limit > 0:
        return events[-limit:]
    return events


def clear_audit_events() -> None:
    """Testler icin bellek ici denetim tamponunu temizler."""
    with _AUDIT_LOCK:
        _AUDIT_BUFFER.clear()
