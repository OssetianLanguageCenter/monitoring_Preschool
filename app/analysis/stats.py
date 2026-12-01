from datetime import datetime

from sqlalchemy import func

from app.model import Answer, Child, Kindergarten, Survey, Teacher, db


def latest_completed_survey_ids():
    """id последнего завершённого опроса для каждого ребёнка."""
    rows = (
        db.session.query(func.max(Survey.id))
        .filter(Survey.completed_at.isnot(None))
        .group_by(Survey.child_id)
        .all()
    )
    return [row[0] for row in rows if row[0] is not None]


def _answered_query(group_col, survey_ids):
    return (
        db.session.query(
            group_col.label("group_id"),
            Survey.group_level.label("level"),
            func.avg(Answer.score).label("avg_score"),
            func.count(func.distinct(Survey.child_id)).label("children"),
        )
        .select_from(Answer)
        .join(Survey, Answer.survey_id == Survey.id)
        .join(Child, Survey.child_id == Child.id)
        .join(Teacher, Child.teacher_id == Teacher.id)
        .join(Kindergarten, Teacher.kindergarten_id == Kindergarten.id)
        .filter(Answer.survey_id.in_(survey_ids))
        .group_by(group_col, Survey.group_level)
    )


def averages_by(group_col):
    """{(id, уровень группы): (средний балл, число детей)}."""
    survey_ids = latest_completed_survey_ids()
    if not survey_ids:
        return {}

    result = {}
    for group_id, level, avg_score, children in _answered_query(
        group_col, survey_ids
    ).all():
        result[(group_id, level)] = (float(avg_score or 0), int(children))
    return result


def _to_datetime(value):
    if value is None or isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def last_completed_by(group_col):
    """{id: дата последнего завершённого опроса}."""
    survey_ids = latest_completed_survey_ids()
    if not survey_ids:
        return {}

    rows = (
        db.session.query(group_col, func.max(Survey.completed_at))
        .select_from(Survey)
        .join(Child, Survey.child_id == Child.id)
        .join(Teacher, Child.teacher_id == Teacher.id)
        .join(Kindergarten, Teacher.kindergarten_id == Kindergarten.id)
        .filter(Survey.id.in_(survey_ids))
        .group_by(group_col)
        .all()
    )
    return {group_id: _to_datetime(value) for group_id, value in rows}
