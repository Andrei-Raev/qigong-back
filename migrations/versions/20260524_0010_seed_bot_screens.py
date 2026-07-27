"""Seed the bot_screens content block with verbatim ТЗ texts.

Revision ID: 20260524_0010
Revises: 20260524_0009
Create Date: 2026-06-26 14:00:00
"""

# ruff: noqa: RUF001

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260524_0010"
down_revision: str | None = "20260524_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_WELCOME_TEXT = (
    "Привет. Ты здесь, потому что чувствуешь: что-то нужно изменить.\n\n"
    "Усталость, которая не проходит после сна. Тревога без причины. "
    "Тело, которое живёт само по себе — без энергии, без радости.\n\n"
    "Цигун — это не про жёсткий спорт. Это медитация в движении — древняя "
    "система работы с жизненной энергией Ци, которая меняет состояние "
    "организма на клеточном уровне.\n\n"
    "Здесь тебя ждут видеопрактики, которые занимают 15–25 минут в день и "
    "дают результат уже с первого занятия."
)

_BENEFITS_TEXT = (
    "Регулярные практики цигун дают:\n\n"
    "Энергию — ты перестаёшь просыпаться разбитым. Тело начинает "
    "восстанавливаться так, как задумано природой.\n\n"
    "Спокойствие — нервная система выходит из режима постоянного стресса. "
    "Реакции становятся мягче, голова — яснее.\n\n"
    "Гормональный баланс — особенно важно для женщин: цикл, настроение, вес "
    "и сон связаны между собой. Цигун работает с корнем, а не с "
    "последствиями.\n\n"
    "Это не обещания. Это то, что происходит, когда ты начинаешь работать с "
    "телом системно."
)

_PAYMENT_TEXT = (
    "Полный доступ ко всем практикам\n\n"
    "450 ₽ в месяц\n\n"
    "Это меньше, чем одна чашка кофе на рабочем перерыве.\n\n"
    "Только разница в том, что кофе даёт 2 часа бодрости — а цигун меняет "
    "твоё тело в каждой его клетке. Это инвестиция в здоровье и активное "
    "долголетие.\n\n"
    "Отменить можно в любой момент — без условий и вопросов."
)

_AFTER_PAYMENT_TEXT = (
    "Отлично, ты внутри.\n"
    "Оплата прошла — доступ открыт.\n\n"
    "Выбери практику, с которой хочешь начать сегодня:\n\n"
    "⚡ Заряд энергии\n"
    "🌿 Мягкое восстановление\n"
    "🌙 Гормональный баланс\n\n"
    "На старте — 3 практики. Новые добавляются — подписчики получают "
    "уведомление автоматически."
)

_HELP_TEXT = (
    "Помощь и поддержка\n\n"
    "Если у тебя возник вопрос по практикам, подписке или оплате — напиши "
    "нам, и мы поможем.\n\n"
    "Контакт поддержки: dianafom1213@gmail.com"
)

_DOCUMENTS_INTRO_TEXT = (
    "Перед началом ознакомься с документами. Нажимая «Принимаю», ты "
    "соглашаешься с условиями публичной оферты, политикой "
    "конфиденциальности и даёшь согласие на обработку персональных данных."
)

_NEW_PRACTICE_TEXT = (
    "Появилась новая практика.\n"
    "{title} — теперь доступна в твоей библиотеке.\n"
    "{description}"
)

_EXPIRY_3D_TEXT = (
    "Твоя подписка заканчивается через 3 дня.\n"
    "Чтобы не терять доступ к практикам — продли её. Это займёт одну минуту.\n"
    "450 ₽/месяц — меньше чашки кофе. Но результат совсем другой."
)

_SUBSCRIPTION_REQUIRED_TEXT = (
    "Доступ к практикам открывается по подписке. Оформи её, чтобы начать "
    "заниматься."
)

_EXPIRED_TEXT = (
    "Доступ к практикам приостановлен — срок подписки истёк. Продли "
    "подписку, чтобы вернуть доступ. После оплаты доступ восстанавливается "
    "немедленно."
)

_BOT_SCREENS_PAYLOAD = {
    "welcome": {"text": _WELCOME_TEXT},
    "benefits": {"text": _BENEFITS_TEXT},
    "payment": {"text": _PAYMENT_TEXT},
    "after_payment": {"text": _AFTER_PAYMENT_TEXT},
    "menu_title": "Выбери раздел:",
    "help": {"text": _HELP_TEXT},
    "documents_intro": {"text": _DOCUMENTS_INTRO_TEXT},
    "subscription": {
        "active": "Твоя подписка активна. Действует до {expires_at}.",
        "cancelled": "Подписка отменена. Доступ сохраняется до {expires_at}.",
        "none": "У тебя пока нет активной подписки.",
        "free_mode": "Сейчас все практики доступны бесплатно.",
    },
    "notifications": {
        "new_practice": {"text": _NEW_PRACTICE_TEXT},
        "expiry_3d": {"text": _EXPIRY_3D_TEXT},
    },
    "errors": {
        "subscription_required": _SUBSCRIPTION_REQUIRED_TEXT,
        "expired": _EXPIRED_TEXT,
    },
    "buttons": {
        "benefits": "Что я получу от практик?",
        "start": "Начать — 450 ₽/месяц",
        "pay": "Оплатить",
        "back": "← Назад",
        "back_to_list": "← К списку практик",
        "watch": "▶ Смотреть практику",
        "practices": "📚 Практики",
        "subscription": "💳 Моя подписка",
        "help": "❓ Помощь",
        "documents": "📄 Документы",
        "accept": "Принимаю",
        "cancel_sub": "Отменить подписку",
        "renew": "Продлить подписку",
        "open_practice": "Открыть практику",
    },
}


def upgrade() -> None:
    """Seed the bot_screens content block."""
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO content_blocks (id, payload, created_at, updated_at)
            VALUES (:id, CAST(:payload AS JSONB), NOW(), NOW())
            ON CONFLICT (id) DO NOTHING
            """,
        ),
        {"id": "bot_screens", "payload": json.dumps(_BOT_SCREENS_PAYLOAD)},
    )


def downgrade() -> None:
    """Remove the bot_screens content block."""
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM content_blocks WHERE id = 'bot_screens'"))
