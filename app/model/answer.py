from datetime import datetime

from . import db


class Answer(db.Model):
    __tablename__ = "answers"
    __table_args__ = (
        db.UniqueConstraint(
            "survey_id", "question_id", name="uq_answer_per_question"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    survey_id = db.Column(
        db.Integer, db.ForeignKey("surveys.id"), nullable=False, index=True
    )
    question_id = db.Column(
        db.Integer, db.ForeignKey("questions.id"), nullable=False
    )
    score = db.Column(db.Integer, nullable=False)
    answered_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    survey = db.relationship("Survey", back_populates="answers")
    question = db.relationship("Question")

    def __repr__(self):
        return f"<Answer survey={self.survey_id} question={self.question_id} score={self.score}>"
