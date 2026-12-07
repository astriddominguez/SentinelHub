from datetime import UTC, datetime
from typing import TypeVar

T = TypeVar("T")

# Every timestamp in the application is stored and handled in UTC.
APP_TIMEZONE = UTC


def current_timestamp() -> str:
    now = datetime.now(UTC)
    return now.isoformat().replace("+00:00", "Z")


def resolve_client_ip(
    x_forwarded_for: str | None,
    x_real_ip: str | None,
    peer_host: str | None,
) -> str:
    if x_forwarded_for:
        first_hop = x_forwarded_for.split(",")[0].strip()
        if first_hop:
            return first_hop
    if x_real_ip and x_real_ip.strip():
        return x_real_ip.strip()
    return peer_host or "unknown"
