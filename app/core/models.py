"""Registry of every SQLAlchemy model.

Importing this module registers all tables in ``Base.metadata``. Alembic
(migrations/env.py) and the tests use it, so both always see the same schema.
When a module adds a model, import it here.
"""

from app.modules.alert.infrastructure.models import AlertModel
from app.modules.audit.infrastructure.models import AuditLogModel
from app.modules.authentication.infrastructure.models import (
    AccessTokenModel,
    AuthenticationModel,
    RefreshTokenModel,
)
from app.modules.health.infrastructure.models import AlembicModel
from app.modules.incident.infrastructure.models import IncidentModel
from app.modules.key.infrastructure.models import KeyModel
from app.modules.notification.infrastructure.models import NotificationModel
from app.modules.shared.infrastructure.models import Base
from app.modules.user.infrastructure.models import UserModel

__all__ = [
    "AccessTokenModel",
    "AlembicModel",
    "AlertModel",
    "AuditLogModel",
    "AuthenticationModel",
    "Base",
    "IncidentModel",
    "KeyModel",
    "NotificationModel",
    "RefreshTokenModel",
    "UserModel",
]
