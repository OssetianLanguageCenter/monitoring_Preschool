from datetime import datetime

from . import db


class Teacher(db.Model):
    __tablename__ = "teachers"

    id = db.Column(db.Integer, primary_key=True)
    fio = db.Column(db.String(200), nullable=False)
    education = db.Column(db.String(255))
    kindergarten_id = db.Column(
        db.Integer, db.ForeignKey("kindergartens.id"), nullable=False, index=True
    )
    group_level = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(30), index=True)
    token = db.Column(db.String(36), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    kindergarten = db.relationship("Kindergarten", back_populates="teachers")
    children = db.relationship("Child", back_populates="teacher", lazy="dynamic")

    def __repr__(self):
        return f"<Teacher {self.fio}>"
