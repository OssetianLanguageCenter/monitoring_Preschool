from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .region import Region
from .kindergarten import Kindergarten
from .teacher import Teacher
from .child import Child
from .question import Question
from .survey import Survey
from .answer import Answer

__all__ = [
    "db",
    "Region",
    "Kindergarten",
    "Teacher",
    "Child",
    "Question",
    "Survey",
    "Answer",
]
