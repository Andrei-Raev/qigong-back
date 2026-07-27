"""SQLAlchemy models registry.

Runtime models live on ``AppBase`` (schema ``app``, Alembic-managed). Content
models live on ``CmsBase`` (schema ``cms``, read-only, owned by Directus) and
are imported here so their mappers configure, but they are intentionally NOT in
the Alembic autogenerate target (``AppBase.metadata``).
"""

from qigong_back.infra.db.models.article import ArticleModel
from qigong_back.infra.db.models.bot_notification import BotNotificationModel
from qigong_back.infra.db.models.content_block import ContentBlockModel
from qigong_back.infra.db.models.course import CourseModel
from qigong_back.infra.db.models.course_tag import CourseTagModel
from qigong_back.infra.db.models.directus_file import DirectusFileModel
from qigong_back.infra.db.models.exercise import ExerciseModel
from qigong_back.infra.db.models.intro_video import IntroVideoModel
from qigong_back.infra.db.models.legal_document import LegalDocumentModel
from qigong_back.infra.db.models.subscription import SubscriptionModel
from qigong_back.infra.db.models.user import UserModel

__all__ = [
    "ArticleModel",
    "BotNotificationModel",
    "ContentBlockModel",
    "CourseModel",
    "CourseTagModel",
    "DirectusFileModel",
    "ExerciseModel",
    "IntroVideoModel",
    "LegalDocumentModel",
    "SubscriptionModel",
    "UserModel",
]
