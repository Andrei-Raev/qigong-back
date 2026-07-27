"""Regression: native-enum columns must persist enum VALUES, not member names.

Without ``values_callable=enum_values`` SQLAlchemy persists member *names*
(e.g. ``BOT_MONTHLY``) while the PostgreSQL enum labels are the lowercase
*values* (``bot_monthly``), which raises ``InvalidTextRepresentation`` on insert.
These checks are DB-free (they introspect the mapped column types).

Only the runtime (``app`` schema) tables use native PostgreSQL enums. Content
enums like ``article_type`` are plain varchars in Directus, so they are not
covered here.
"""

from qigong_back.infra.db.models.bot_notification import (
    BotNotificationModel,
    NotificationStatusEnum,
    NotificationTypeEnum,
)
from qigong_back.infra.db.models.subscription import PlanTypeEnum, SubscriptionModel


def _column_enum_labels(model: type, column: str) -> list[str]:
    return list(model.__table__.c[column].type.enums)


def test_plan_type_column_persists_lowercase_values() -> None:
    labels = _column_enum_labels(SubscriptionModel, "plan_type")
    assert labels == [member.value for member in PlanTypeEnum]
    assert "bot_monthly" in labels
    assert "BOT_MONTHLY" not in labels


def test_notification_columns_persist_lowercase_values() -> None:
    assert _column_enum_labels(BotNotificationModel, "type") == [
        member.value for member in NotificationTypeEnum
    ]
    assert _column_enum_labels(BotNotificationModel, "status") == [
        member.value for member in NotificationStatusEnum
    ]
    assert "WELCOME" not in _column_enum_labels(BotNotificationModel, "type")
