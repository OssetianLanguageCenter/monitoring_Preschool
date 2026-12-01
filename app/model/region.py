from . import db


class Region(db.Model):
    """Справочник районов республики."""

    __tablename__ = "regions"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)

    kindergartens = db.relationship("Kindergarten", back_populates="region")

    def __repr__(self):
        return f"<Region {self.name}>"
