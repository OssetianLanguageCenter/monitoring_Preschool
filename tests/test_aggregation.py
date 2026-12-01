import unittest
from datetime import datetime, timedelta

from app import create_app
from app.model import (
    Answer,
    Child,
    Kindergarten,
    Question,
    Region,
    Survey,
    Teacher,
    db,
)


class MonitoringTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "AUTO_SEED": False,
            }
        )
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        self.region = Region(name="Тестовый", sort_order=1)
        db.session.add(self.region)
        db.session.flush()

        self.kindergarten = Kindergarten(
            region_id=self.region.id, name="ДОУ №1", locality="Тестовый город"
        )
        db.session.add(self.kindergarten)
        db.session.flush()

        self.teacher = Teacher(
            fio="Иванова Мария",
            education="высшее",
            kindergarten_id=self.kindergarten.id,
            group_level="preparatory",
            phone="+7 900 000-00-00",
            token="teacher-token-1",
        )
        db.session.add(self.teacher)
        db.session.flush()

        self.child = Child(teacher_id=self.teacher.id, nickname="Алан")
        db.session.add(self.child)
        db.session.flush()

        self.q1 = Question(
            group_level="preparatory", text="Вопрос 1", sort_order=1
        )
        self.q2 = Question(
            group_level="preparatory", text="Вопрос 2", sort_order=2
        )
        db.session.add_all([self.q1, self.q2])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    # ------------------------------------------------------------------
    # Помощники
    # ------------------------------------------------------------------

    def add_survey(self, child, scores, completed=True, days_ago=0):
        created = datetime(2026, 1, 10) - timedelta(days=days_ago)
        survey = Survey(
            child_id=child.id,
            group_level="preparatory",
            created_at=created,
            completed_at=created if completed else None,
        )
        db.session.add(survey)
        db.session.flush()
        for question, score in zip([self.q1, self.q2], scores):
            db.session.add(
                Answer(
                    survey_id=survey.id,
                    question_id=question.id,
                    score=score,
                    answered_at=created,
                )
            )
        db.session.commit()
        return survey

    # ------------------------------------------------------------------
    # Агрегация
    # ------------------------------------------------------------------

    def test_only_last_completed_survey_counts(self):
        from app.analysis.stats import averages_by

        self.add_survey(self.child, [0, 0], days_ago=30)
        latest = self.add_survey(self.child, [3, 3], days_ago=10)
        self.add_survey(self.child, [1, 1], completed=False, days_ago=5)

        self.add_survey(self._second_child(), [1, 1], days_ago=7)

        stats = averages_by(Kindergarten.region_id)
        average, children = stats[(self.region.id, "preparatory")]

        self.assertEqual(children, 2)
        self.assertAlmostEqual(average, 2.0)

        latest_id = latest.id
        self.assertIsNotNone(
            db.session.get(Survey, latest_id).completed_at
        )

    def _second_child(self):
        child = Child(teacher_id=self.teacher.id, nickname="Элина")
        db.session.add(child)
        db.session.commit()
        return child

    def test_skip_advances_without_saving_answer(self):
        survey = Survey(child_id=self.child.id, group_level="preparatory")
        db.session.add(survey)
        db.session.commit()

        questions = Question.for_group("preparatory")
        self.assertEqual(len(questions), 2)
        self.assertEqual(len(survey.remaining_questions(questions)), 2)

        survey.skip_question(self.q1.id)
        db.session.commit()
        remaining = survey.remaining_questions(questions)
        self.assertEqual([question.id for question in remaining], [self.q2.id])

        survey.skip_question(self.q2.id)
        db.session.commit()
        self.assertEqual(survey.remaining_questions(questions), [])
        self.assertEqual(survey.answered_question_ids, set())

    def test_question_fallback_for_missing_group(self):
        self.assertEqual(len(Question.for_group("junior")), 2)
        self.assertEqual(len(Question.for_group("middle")), 2)

    # ------------------------------------------------------------------
    # Полный поток воспитателя
    # ------------------------------------------------------------------

    def test_teacher_flow(self):
        client = self.app.test_client()

        response = client.get("/")
        self.assertEqual(response.status_code, 302)

        response = client.post(
            "/profile",
            data={
                "fio": "Петрова Анна",
                "education": "высшее",
                "region_id": str(self.region.id),
                "kindergarten": "ДОУ №1",
                "locality": "Тестовый город",
                "group_level": "preparatory",
                "phone": "+7 900 111-22-33",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Дети", response.get_data(as_text=True))

        response = client.post(
            "/children", data={"nickname": "Алан"}, follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("Вопрос 1 из 2", page)

        survey = Survey.query.order_by(Survey.id.desc()).first()
        self.assertIsNone(survey.completed_at)

        response = client.post(
            f"/survey/{survey.id}/answer", data={"score": "3"},
            follow_redirects=True,
        )
        self.assertIn("Вопрос 2 из 2", response.get_data(as_text=True))

        response = client.post(
            f"/survey/{survey.id}/answer", data={"skip": "1"},
            follow_redirects=True,
        )
        page = response.get_data(as_text=True)
        self.assertIn("Опрос завершён", page)

        db.session.expire_all()
        survey = db.session.get(Survey, survey.id)
        self.assertIsNotNone(survey.completed_at)
        self.assertEqual(len(survey.answers), 1)
        self.assertEqual(len(survey.skipped_question_ids), 1)

    def test_analysis_pages_render(self):
        self.add_survey(self.child, [3, 2])

        client = self.app.test_client()
        for url in [
            "/analysis",
            f"/analysis/region/{self.region.id}",
            f"/analysis/kindergarten/{self.kindergarten.id}",
            "/analysis/fragment",
        ]:
            response = client.get(url)
            self.assertEqual(response.status_code, 200, url)


if __name__ == "__main__":
    unittest.main()
