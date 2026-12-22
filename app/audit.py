from datetime import datetime, timezone
from typing import Any

_AUDIT_LOG: list[dict[str, Any]] = []
MAX_LOGS = 200

def record_audit(event_type: str, session_id: str, detail: str) -> None:
    _AUDIT_LOG.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "session_id": session_id,
        "detail": detail,
    })
    if len(_AUDIT_LOG) > MAX_LOGS:
        del _AUDIT_LOG[0 : len(_AUDIT_LOG) - MAX_LOGS]

def get_audit_logs(limit: int = 30) -> list[dict[str, Any]]:
    return list(reversed(_AUDIT_LOG[-limit:]))