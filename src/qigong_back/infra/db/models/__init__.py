"""SQLAlchemy models registry for Alembic autogenerate."""

from qigong_back.infra.db.models.article import ArticleModel
from qigong_back.infra.db.models.course import CourseModel
from qigong_back.infra.db.models.exercise import ExerciseModel

__all__ = ["ArticleModel", "CourseModel", "ExerciseModel"]
