from datetime import datetime

from . import db


class Child(db.Model):
    __tablename__ = "children"
    __table_args__ = (
        db.UniqueConstraint(
            "teacher_id", "nickname", name="uq_child_nickname_per_teacher"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(
        db.Integer, db.ForeignKey("teachers.id"), nullable=False, index=True
    )
    nickname = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    teacher = db.relationship("Teacher", back_populates="children")
    surveys = db.relationship(
        "Survey", back_populates="child", order_by="Survey.id"
    )

    def __repr__(self):
        return f"<Child {self.nickname}>"
