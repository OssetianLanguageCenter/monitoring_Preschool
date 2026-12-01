from datetime import datetime

from . import db


class Survey(db.Model):
    """Один опрос ребёнка. Завершённый опрос участвует в аналитике."""

    __tablename__ = "surveys"
    __table_args__ = (
        db.Index("ix_surveys_child_completed", "child_id", "completed_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(
        db.Integer, db.ForeignKey("children.id"), nullable=False, index=True
    )
    group_level = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    # id вопросов, которые воспитатель пропустил в этом опросе (через запятую)
    skipped = db.Column(db.String(500), nullable=False, default="")

    child = db.relationship("Child", back_populates="surveys")
    answers = db.relationship(
        "Answer",
        back_populates="survey",
        cascade="all, delete-orphan",
        order_by="Answer.id",
    )

    @property
    def answered_question_ids(self):
        return {answer.question_id for answer in self.answers}

    @property
    def skipped_question_ids(self):
        ids = set()
        for part in (self.skipped or "").split(","):
            part = part.strip()
            if part.isdigit():
                ids.add(int(part))
        return ids

    def skip_question(self, question_id):
        ids = self.skipped_question_ids
        ids.add(question_id)
        self.skipped = ",".join(str(item) for item in sorted(ids))

    def remaining_questions(self, questions):
        done = self.answered_question_ids | self.skipped_question_ids
        return [question for question in questions if question.id not in done]

    @property
    def is_completed(self):
        return self.completed_at is not None

    def __repr__(self):
        return f"<Survey {self.id} child={self.child_id}>"
