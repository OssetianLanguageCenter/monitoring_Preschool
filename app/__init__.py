import os

from flask import Flask

from config import Config

from .model import db


def _ensure_sqlite_directory(app):
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if not uri.startswith("sqlite:///") or ":memory:" in uri:
        return
    path = uri[len("sqlite:///"):]
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    _ensure_sqlite_directory(app)

    db.init_app(app)

    from .analysis.routes import bp as analysis_bp
    from .collection.routes import bp as collection_bp

    app.register_blueprint(collection_bp)
    app.register_blueprint(analysis_bp)

    @app.cli.command("seed")
    def seed_command():
        """Заполнить справочник районов и вопросы."""
        from .seed import seed_all

        seed_all()

    @app.context_processor
    def inject_layout_settings():
        return {
            "GROUP_LEVELS": app.config["GROUP_LEVELS"],
            "REFRESH_SECONDS": app.config["ANALYSIS_REFRESH_SECONDS"],
        }

    with app.app_context():
        db.create_all()
        if app.config.get("AUTO_SEED"):
            from .seed import seed_all

            seed_all()

    return app
