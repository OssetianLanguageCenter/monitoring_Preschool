"""Демонстрационные данные для проверки интерфейса и аналитики.

Запуск из корня проекта:
    .venv\\Scripts\\python tools\\demo_data.py

Повторный запуск ничего не меняет: если демо-воспитатель уже есть, скрипт выходит.
"""

import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app  # noqa: E402
from app.model import (  # noqa: E402
    Answer,
    Child,
    Kindergarten,
    Question,
    Region,
    Survey,
    Teacher,
    db,
)

DEMO_TEACHER = "Иванова Мария Сергеевна"
CHILDREN_BY_GROUP = {
    "preparatory": ["Алан", "Элина", "Сармат"],
    "junior": ["Зарина", "Тимур"],
    "middle": ["Агунда", "Давид", "Камила"],
}
SCORE_RANGES = {"preparatory": (1, 3), "junior": (0, 2), "middle": (0, 3)}
TEACHERS = [
    ("Иванова Мария Сергеевна", "Высшее, первая категория", "Иристонский", "ДОУ №27", "г. Владикавказ", "preparatory", "+7 900 111-11-11"),
    ("Петрова Анна Викторовна", "Среднее специальное", "Иристонский", "ДОУ №27", "г. Владикавказ", "junior", "+7 900 222-22-22"),
    ("Сидорова Ольга Петровна", "Высшее", "Иристонский", "ДОУ №34", "г. Владикавказ", "middle", "+7 900 333-33-33"),
    ("Кучиева Зарина Аслановна", "Высшее, высшая категория", "Пригородный", "ДОУ №65", "с. Октябрьское", "preparatory", "+7 900 444-44-44"),
]


def main():
    random.seed(7)
    app = create_app()

    with app.app_context():
        if Teacher.query.filter_by(fio=DEMO_TEACHER).first():
            print("Демо-данные уже загружены.")
            return

        regions = {region.name: region for region in Region.query.all()}
        questions = Question.for_group("preparatory")
        if not questions:
            raise SystemExit("Нет вопросов в базе. Запустите приложение один раз.")

        def kindergarten(region_name, name, locality):
            region = regions[region_name]
            item = Kindergarten.query.filter_by(
                region_id=region.id, name=name, locality=locality
            ).first()
            if item is None:
                item = Kindergarten(
                    region_id=region.id, name=name, locality=locality
                )
                db.session.add(item)
                db.session.flush()
            return item

        now = datetime.utcnow()
        for fio, education, region_name, kg_name, locality, group_level, phone in TEACHERS:
            kg = kindergarten(region_name, kg_name, locality)
            teacher = Teacher(
                fio=fio,
                education=education,
                kindergarten_id=kg.id,
                group_level=group_level,
                phone=phone,
                token=str(uuid.uuid4()),
            )
            db.session.add(teacher)
            db.session.flush()

            for index, nickname in enumerate(CHILDREN_BY_GROUP[group_level]):
                child = Child(teacher_id=teacher.id, nickname=nickname)
                db.session.add(child)
                db.session.flush()

                completed = now - timedelta(days=12 + index)
                survey = Survey(
                    child_id=child.id,
                    group_level=group_level,
                    created_at=completed,
                    completed_at=completed,
                )
                db.session.add(survey)
                db.session.flush()

                low, high = SCORE_RANGES[group_level]
                for question in questions:
                    db.session.add(
                        Answer(
                            survey_id=survey.id,
                            question_id=question.id,
                            score=random.randint(low, high),
                            answered_at=completed,
                        )
                    )

        db.session.commit()
        print(
            f"Готово: воспитателей {Teacher.query.count()}, "
            f"детей {Child.query.count()}, опросов {Survey.query.count()}."
        )


if __name__ == "__main__":
    main()
