from . import db


class Kindergarten(db.Model):
    __tablename__ = "kindergartens"
    __table_args__ = (
        db.UniqueConstraint(
            "region_id", "name", "locality", name="uq_kindergarten_in_region"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    region_id = db.Column(
        db.Integer, db.ForeignKey("regions.id"), nullable=False, index=True
    )
    name = db.Column(db.String(200), nullable=False)
    locality = db.Column(db.String(200), nullable=False)

    region = db.relationship("Region", back_populates="kindergartens")
    teachers = db.relationship("Teacher", back_populates="kindergarten")

    def __repr__(self):
        return f"<Kindergarten {self.name} ({self.locality})>"
