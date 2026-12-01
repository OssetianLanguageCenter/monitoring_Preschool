import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "instance" / "monitoring.sqlite"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-monitoring")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + DEFAULT_DB_PATH.as_posix()
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    PERMANENT_SESSION_LIFETIME = timedelta(days=365)
    SESSION_COOKIE_NAME = "monitoring_teacher"
    SESSION_COOKIE_SAMESITE = "Lax"

    # Уровни групп: ключ хранится в БД, значение показывается в интерфейсе.
    GROUP_LEVELS = {
        "junior": "Младшая",
        "middle": "Средняя",
        "preparatory": "Подготовительная",
    }
    # Если для группы нет своего набора вопросов, берём этот набор.
    DEFAULT_QUESTIONS_LEVEL = "preparatory"

    ANALYSIS_REFRESH_SECONDS = 15
    AUTO_SEED = True
