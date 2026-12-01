import uuid
from datetime import datetime

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func

from app.model import Answer, Child, Kindergarten, Question, Region, Survey, Teacher, db

bp = Blueprint("collection", __name__)


# ---------------------------------------------------------------------------
# Помощники
# ---------------------------------------------------------------------------


def current_teacher():
    token = session.get("teacher_token")
    if not token:
        return None
    return Teacher.query.filter_by(token=token).first()


def _login(teacher):
    session.permanent = True
    session["teacher_token"] = teacher.token


def _empty_form():
    return {
        "fio": "",
        "education": "",
        "region_id": "",
        "kindergarten": "",
        "locality": "",
        "group_level": "",
        "phone": "",
    }


def _form_from_teacher(teacher):
    kindergarten = teacher.kindergarten
    return {
        "fio": teacher.fio or "",
        "education": teacher.education or "",
        "region_id": kindergarten.region_id if kindergarten else "",
        "kindergarten": kindergarten.name if kindergarten else "",
        "locality": kindergarten.locality if kindergarten else "",
        "group_level": teacher.group_level or "",
        "phone": teacher.phone or "",
    }


def _kindergarten_names():
    rows = (
        db.session.query(Kindergarten.name)
        .distinct()
        .order_by(Kindergarten.name)
        .all()
    )
    return [row[0] for row in rows]


def _teacher_or_redirect():
    teacher = current_teacher()
    if teacher is None:
        flash("Сначала укажите данные воспитателя", "info")
    return teacher


def _owned_survey(survey_id):
    teacher = current_teacher()
    if teacher is None:
        return None, None
    survey = db.session.get(Survey, survey_id)
    if survey is None or survey.child.teacher_id != teacher.id:
        abort(404)
    return teacher, survey


def _as_datetime(value):
    if value is None or isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Профиль воспитателя
# ---------------------------------------------------------------------------


@bp.route("/")
def index():
    if current_teacher() is None:
        return redirect(url_for("collection.profile"))
    return redirect(url_for("collection.children"))


@bp.route("/profile", methods=["GET", "POST"])
def profile():
    teacher = current_teacher()
    regions = Region.query.order_by(Region.sort_order, Region.name).all()

    if request.method == "POST":
        form = {
            "fio": request.form.get("fio", "").strip(),
            "education": request.form.get("education", "").strip(),
            "region_id": request.form.get("region_id", "").strip(),
            "kindergarten": " ".join(
                request.form.get("kindergarten", "").split()
            ),
            "locality": " ".join(request.form.get("locality", "").split()),
            "group_level": request.form.get("group_level", "").strip(),
            "phone": request.form.get("phone", "").strip(),
        }

        region = None
        if form["region_id"].isdigit():
            region = db.session.get(Region, int(form["region_id"]))

        errors = []
        if not form["fio"]:
            errors.append("Укажите ФИО")
        elif len(form["fio"]) > 200:
            errors.append("ФИО слишком длинное")
        if form["group_level"] not in current_app.config["GROUP_LEVELS"]:
            errors.append("Выберите уровень группы")
        if region is None:
            errors.append("Выберите район")
        if not form["kindergarten"]:
            errors.append("Укажите детский сад")
        if not form["locality"]:
            errors.append("Укажите населённый пункт")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "collection/profile.html",
                form=form,
                regions=regions,
                teacher=teacher,
                kindergarten_names=_kindergarten_names(),
            )

        kindergarten = Kindergarten.query.filter_by(
            region_id=region.id,
            name=form["kindergarten"],
            locality=form["locality"],
        ).first()
        if kindergarten is None:
            kindergarten = Kindergarten(
                region_id=region.id,
                name=form["kindergarten"],
                locality=form["locality"],
            )
            db.session.add(kindergarten)
            db.session.flush()

        if teacher is None:
            teacher = Teacher(
                token=str(uuid.uuid4()), created_at=datetime.utcnow()
            )
            db.session.add(teacher)

        teacher.fio = form["fio"]
        teacher.education = form["education"] or None
        teacher.kindergarten_id = kindergarten.id
        teacher.group_level = form["group_level"]
        teacher.phone = form["phone"] or None
        db.session.commit()

        _login(teacher)
        flash("Данные воспитателя сохранены", "success")
        return redirect(url_for("collection.children"))

    form = _form_from_teacher(teacher) if teacher else _empty_form()
    return render_template(
        "collection/profile.html",
        form=form,
        regions=regions,
        teacher=teacher,
        kindergarten_names=_kindergarten_names(),
    )


@bp.route("/profile/find", methods=["POST"])
def find_profile():
    query = request.form.get("query", "").strip()
    if not query:
        flash("Введите телефон или ФИО", "error")
        return redirect(url_for("collection.profile"))

    matches = Teacher.query.filter(Teacher.phone == query).all()
    if not matches:
        needle = query.casefold()
        matches = [
            teacher
            for teacher in Teacher.query.order_by(Teacher.fio).all()
            if needle in (teacher.fio or "").casefold()
        ]

    if not matches:
        flash("Воспитатель не найден. Проверьте телефон или ФИО", "error")
        return redirect(url_for("collection.profile"))

    if len(matches) == 1:
        _login(matches[0])
        flash(f"С возвращением, {matches[0].fio}", "success")
        return redirect(url_for("collection.children"))

    return render_template("collection/find_result.html", matches=matches)


@bp.route("/profile/restore/<int:teacher_id>", methods=["POST"])
def restore_profile(teacher_id):
    teacher = db.session.get(Teacher, teacher_id)
    if teacher is None:
        abort(404)
    _login(teacher)
    flash(f"С возвращением, {teacher.fio}", "success")
    return redirect(url_for("collection.children"))


@bp.route("/profile/logout", methods=["POST"])
def logout():
    session.pop("teacher_token", None)
    flash("Введите данные другого воспитателя", "info")
    return redirect(url_for("collection.profile"))


# ---------------------------------------------------------------------------
# Дети
# ---------------------------------------------------------------------------


@bp.route("/children")
def children():
    teacher = _teacher_or_redirect()
    if teacher is None:
        return redirect(url_for("collection.profile"))

    rows = (
        db.session.query(Child, func.max(Survey.completed_at))
        .outerjoin(Survey, Survey.child_id == Child.id)
        .filter(Child.teacher_id == teacher.id)
        .group_by(Child.id)
        .order_by(Child.nickname)
        .all()
    )
    rows = [(child, _as_datetime(last)) for child, last in rows]
    return render_template("collection/children.html", teacher=teacher, rows=rows)


@bp.route("/children", methods=["POST"])
def add_child():
    teacher = _teacher_or_redirect()
    if teacher is None:
        return redirect(url_for("collection.profile"))

    nickname = request.form.get("nickname", "").strip()
    if not nickname:
        flash("Введите имя (псевдоним) ребёнка", "error")
        return redirect(url_for("collection.children"))
    if len(nickname) > 120:
        flash("Имя (псевдоним) слишком длинное", "error")
        return redirect(url_for("collection.children"))

    child = Child.query.filter_by(
        teacher_id=teacher.id, nickname=nickname
    ).first()
    if child is None:
        child = Child(teacher_id=teacher.id, nickname=nickname)
        db.session.add(child)
        db.session.commit()

    survey = Survey(
        child_id=child.id,
        group_level=teacher.group_level,
        created_at=datetime.utcnow(),
    )
    db.session.add(survey)
    db.session.commit()
    return redirect(url_for("collection.survey", survey_id=survey.id))


@bp.route("/children/<int:child_id>/survey", methods=["POST"])
def start_survey(child_id):
    teacher = _teacher_or_redirect()
    if teacher is None:
        return redirect(url_for("collection.profile"))

    child = db.session.get(Child, child_id)
    if child is None or child.teacher_id != teacher.id:
        abort(404)

    survey = Survey(
        child_id=child.id,
        group_level=teacher.group_level,
        created_at=datetime.utcnow(),
    )
    db.session.add(survey)
    db.session.commit()
    return redirect(url_for("collection.survey", survey_id=survey.id))


# ---------------------------------------------------------------------------
# Опрос
# ---------------------------------------------------------------------------


@bp.route("/survey/<int:survey_id>")
def survey(survey_id):
    teacher, survey = _owned_survey(survey_id)
    if teacher is None:
        return redirect(url_for("collection.profile"))

    questions = Question.for_group(survey.group_level)
    if not questions:
        flash("Для этой группы ещё нет вопросов", "error")
        return redirect(url_for("collection.children"))

    remaining = survey.remaining_questions(questions)
    if not remaining:
        if survey.completed_at is None:
            survey.completed_at = datetime.utcnow()
            db.session.commit()
            flash(f"Опрос завершён: {survey.child.nickname}", "success")
        return redirect(url_for("collection.children"))

    question = remaining[0]
    number = questions.index(question) + 1
    previous = questions[number - 2] if number > 1 else None
    show_block_title = previous is None or (
        (previous.block_title or "") != (question.block_title or "")
    )
    return render_template(
        "collection/survey.html",
        survey=survey,
        child=survey.child,
        question=question,
        number=number,
        total=len(questions),
        answered_count=len(survey.answered_question_ids),
        show_block_title=show_block_title,
    )


@bp.route("/survey/<int:survey_id>/answer", methods=["POST"])
def answer(survey_id):
    teacher, survey = _owned_survey(survey_id)
    if teacher is None:
        return redirect(url_for("collection.profile"))

    questions = Question.for_group(survey.group_level)
    remaining = survey.remaining_questions(questions)
    if not remaining:
        return redirect(url_for("collection.survey", survey_id=survey.id))

    question = remaining[0]

    if request.form.get("skip"):
        survey.skip_question(question.id)
        db.session.commit()
        return redirect(url_for("collection.survey", survey_id=survey.id))

    score = request.form.get("score", type=int)
    if score not in (0, 1, 2, 3):
        flash("Выберите уровень ответа", "error")
        return redirect(url_for("collection.survey", survey_id=survey.id))

    existing = Answer.query.filter_by(
        survey_id=survey.id, question_id=question.id
    ).first()
    if existing is None:
        db.session.add(
            Answer(
                survey_id=survey.id,
                question_id=question.id,
                score=score,
                answered_at=datetime.utcnow(),
            )
        )
        db.session.commit()

    return redirect(url_for("collection.survey", survey_id=survey.id))
