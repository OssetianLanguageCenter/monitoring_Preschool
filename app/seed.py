import json
from pathlib import Path

from .model import Question, Region, db

DATA_DIR = Path(__file__).resolve().parent / "data"


def _load(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def seed_regions():
    """Заполняет справочник районов, если он пуст."""
    if Region.query.count():
        return 0

    regions = _load("regions.json")
    for index, item in enumerate(regions, start=1):
        db.session.add(
            Region(name=item["name"], sort_order=item.get("sort_order", index))
        )
    db.session.commit()
    return len(regions)


def seed_questions():
    """Заполняет вопросы диагностики, если таблица пуста."""
    if Question.query.count():
        return 0

    data = _load("questions.json")
    order = 0
    count = 0
    for block in data["blocks"]:
        for text in block["questions"]:
            order += 1
            count += 1
            db.session.add(
                Question(
                    group_level=data["group_level"],
                    block_title=block.get("title") or None,
                    text=text,
                    sort_order=order,
                    is_active=True,
                )
            )
    db.session.commit()
    return count


def seed_all():
    regions = seed_regions()
    questions = seed_questions()
    return f"Районы: добавлено {regions}, вопросы: добавлено {questions}"
