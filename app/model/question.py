from flask import current_app

from . import db


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    group_level = db.Column(db.String(20), nullable=False, index=True)
    block_title = db.Column(db.String(500))
    text = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    @classmethod
    def for_group(cls, group_level, fallback=None):
        """Вопросы для группы; если своего набора нет — набор по умолчанию."""
        questions = (
            cls.query.filter_by(group_level=group_level, is_active=True)
            .order_by(cls.sort_order)
            .all()
        )
        if questions:
            return questions

        if fallback is None:
            fallback = current_app.config.get(
                "DEFAULT_QUESTIONS_LEVEL", "preparatory"
            )
        if group_level == fallback:
            return []
        return (
            cls.query.filter_by(group_level=fallback, is_active=True)
            .order_by(cls.sort_order)
            .all()
        )

    def __repr__(self):
        return f"<Question {self.sort_order}: {self.text[:30]}>"
