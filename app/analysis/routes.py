from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
)

from app.model import Kindergarten, Region, Teacher, db

from . import stats

bp = Blueprint("analysis", __name__, url_prefix="/analysis")


def _levels():
    return list(current_app.config["GROUP_LEVELS"].keys())


def _collect(group_stats, entity_id):
    levels = {}
    children = 0
    for level in _levels():
        item = group_stats.get((entity_id, level))
        if item:
            levels[level] = item[0]
            children += item[1]
    return children, levels


def _weighted_totals(group_stats, entity_ids):
    entity_ids = set(entity_ids)
    totals = {}
    for level in _levels():
        weighted = [
            item
            for (entity_id, item_level), item in group_stats.items()
            if item_level == level and entity_id in entity_ids
        ]
        if weighted:
            total_children = sum(count for _, count in weighted)
            totals[level] = (
                sum(avg * count for avg, count in weighted) / total_children
            )
        else:
            totals[level] = None
    return totals


# ---------------------------------------------------------------------------
# Районы
# ---------------------------------------------------------------------------


def _index_context():
    region_stats = stats.averages_by(Kindergarten.region_id)
    regions = Region.query.order_by(Region.sort_order, Region.name).all()

    rows = []
    total_children = 0
    for region in regions:
        children, levels = _collect(region_stats, region.id)
        total_children += children
        rows.append({"region": region, "children": children, "levels": levels})

    return {
        "rows": rows,
        "totals": _weighted_totals(
            region_stats, [row["region"].id for row in rows]
        ),
        "total_children": total_children,
    }


@bp.route("/", strict_slashes=False)
def index():
    return render_template("analysis/index.html", **_index_context())


@bp.route("/fragment")
def index_fragment():
    return render_template("analysis/_regions_table.html", **_index_context())


# ---------------------------------------------------------------------------
# Один район
# ---------------------------------------------------------------------------


def _region_context(region_id):
    region = db.session.get(Region, region_id)
    if region is None:
        abort(404)

    kindergarten_stats = stats.averages_by(Kindergarten.id)
    kindergartens = (
        Kindergarten.query.filter_by(region_id=region.id)
        .order_by(Kindergarten.name, Kindergarten.locality)
        .all()
    )

    rows = []
    total_children = 0
    for kindergarten in kindergartens:
        children, levels = _collect(kindergarten_stats, kindergarten.id)
        total_children += children
        rows.append(
            {
                "kindergarten": kindergarten,
                "children": children,
                "levels": levels,
            }
        )

    return {
        "region": region,
        "rows": rows,
        "totals": _weighted_totals(kindergarten_stats, [row["kindergarten"].id for row in rows]),
        "total_children": total_children,
    }


@bp.route("/region/<int:region_id>")
def region(region_id):
    return render_template("analysis/region.html", **_region_context(region_id))


@bp.route("/region/<int:region_id>/fragment")
def region_fragment(region_id):
    return render_template(
        "analysis/_region_table.html", **_region_context(region_id)
    )


# ---------------------------------------------------------------------------
# Один детский сад
# ---------------------------------------------------------------------------


def _kindergarten_context(kindergarten_id):
    kindergarten = db.session.get(Kindergarten, kindergarten_id)
    if kindergarten is None:
        abort(404)

    teacher_stats = stats.averages_by(Teacher.id)
    last_dates = stats.last_completed_by(Teacher.id)
    teachers = (
        Teacher.query.filter_by(kindergarten_id=kindergarten.id)
        .order_by(Teacher.fio)
        .all()
    )

    rows = []
    total_children = 0
    for teacher in teachers:
        children, levels = _collect(teacher_stats, teacher.id)
        total_children += children
        rows.append(
            {
                "teacher": teacher,
                "children": children,
                "levels": levels,
                "last": last_dates.get(teacher.id),
            }
        )

    return {
        "kindergarten": kindergarten,
        "region": kindergarten.region,
        "rows": rows,
        "total_children": total_children,
    }


@bp.route("/kindergarten/<int:kindergarten_id>")
def kindergarten(kindergarten_id):
    return render_template(
        "analysis/kindergarten.html", **_kindergarten_context(kindergarten_id)
    )


@bp.route("/kindergarten/<int:kindergarten_id>/fragment")
def kindergarten_fragment(kindergarten_id):
    return render_template(
        "analysis/_kindergarten_table.html",
        **_kindergarten_context(kindergarten_id),
    )
