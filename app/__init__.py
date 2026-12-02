
import os

from flask import Flask, redirect, url_for, session, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv
from app.translations import (
    TRANSLATIONS,
    SUPPORTED_LANGUAGES,
    get_current_language,
    tr,
    translate_crop_name,
    translate_soil_type,
    translate_location,
)

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()


# --------------------------------------------------
# SYNCHRONIZE EXISTING SQLITE DATABASE
# --------------------------------------------------

def _sync_sqlite_schema(app, db_instance):
    """
    Add missing columns to existing SQLite tables
    without deleting existing data.
    """
    from sqlalchemy import text

    with app.app_context():
        engine = db_instance.engine

        if "sqlite" in str(engine.url):
            with engine.connect() as conn:

                # ----------------------------------
                # FIELDS TABLE
                # ----------------------------------

                field_cols = [
                    row[1]
                    for row in conn.execute(
                        text("PRAGMA table_info(fields)")
                    ).fetchall()
                ]

                if field_cols:

                    if "location" not in field_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE fields "
                                "ADD COLUMN location VARCHAR(150) DEFAULT ''"
                            )
                        )

                    if "area" not in field_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE fields "
                                "ADD COLUMN area FLOAT DEFAULT 1.0"
                            )
                        )

                    if "created_at" not in field_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE fields "
                                "ADD COLUMN created_at DATETIME"
                            )
                        )

                    # New column: farm latitude
                    if "latitude" not in field_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE fields "
                                "ADD COLUMN latitude FLOAT"
                            )
                        )

                    # New column: farm longitude
                    if "longitude" not in field_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE fields "
                                "ADD COLUMN longitude FLOAT"
                            )
                        )

                # ----------------------------------
                # SOIL ANALYSES TABLE
                # ----------------------------------

                soil_cols = [
                    row[1]
                    for row in conn.execute(
                        text("PRAGMA table_info(soil_analyses)")
                    ).fetchall()
                ]

                if soil_cols:

                    if "ph" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN ph FLOAT DEFAULT 6.5"
                            )
                        )

                    if "temperature" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN temperature FLOAT DEFAULT 25.0"
                            )
                        )

                    if "humidity" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN humidity FLOAT DEFAULT 60.0"
                            )
                        )

                    if "moisture" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN moisture FLOAT DEFAULT 40.0"
                            )
                        )

                    if "soil_type" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN soil_type "
                                "VARCHAR(50) DEFAULT 'Loamy'"
                            )
                        )

                    if "crop_type" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN crop_type VARCHAR(100) DEFAULT ''"
                            )
                        )

                    if "recommended_fertilizer" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN recommended_fertilizer "
                                "VARCHAR(100)"
                            )
                        )

                    if "confidence" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN confidence FLOAT"
                            )
                        )

                    if "created_at" not in soil_cols:
                        conn.execute(
                            text(
                                "ALTER TABLE soil_analyses "
                                "ADD COLUMN created_at DATETIME"
                            )
                        )

                # ----------------------------------
                # USERS TABLE
                # ----------------------------------

                user_cols = [
                    row[1]
                    for row in conn.execute(
                        text("PRAGMA table_info(users)")
                    ).fetchall()
                ]

                if user_cols and "created_at" not in user_cols:
                    conn.execute(
                        text(
                            "ALTER TABLE users "
                            "ADD COLUMN created_at DATETIME"
                        )
                    )

                # Commit all schema updates
                conn.commit()


# --------------------------------------------------
# CREATE FLASK APPLICATION
# --------------------------------------------------

def create_app():
    app = Flask(__name__)

    # Application configuration
    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        "dev-secret-key-change-this"
    )
    app.json.ensure_ascii = False

    os.makedirs(app.instance_path, exist_ok=True)

    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "sqlite:///fertilizer.db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Image upload configuration
    upload_dir = os.path.join(
        app.root_path,
        "static",
        "uploads"
    )

    os.makedirs(upload_dir, exist_ok=True)

    app.config["UPLOAD_FOLDER"] = upload_dir
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

    # Initialize Flask extensions
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "error"

    @login_manager.unauthorized_handler
    def unauthorized():
        flash(tr("login_required_msg"), "error")
        return redirect(url_for("auth.login", next=request.full_path if request.query_string else request.path))

    # ----------------------------------------------
    # LOAD USER
    # ----------------------------------------------

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User

        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    # ----------------------------------------------
    # PROVIDE TRANSLATIONS TO ALL TEMPLATES
    # ----------------------------------------------

    @app.context_processor
    def inject_translations():
        language = get_current_language()

        return {
            "t": TRANSLATIONS[language],
            "current_language": language,
            "supported_languages": SUPPORTED_LANGUAGES,
            "translate_crop": lambda name: translate_crop_name(name, language),
            "translate_soil": lambda name: translate_soil_type(name, language),
            "translate_location": lambda loc: translate_location(loc, language),
        }

    # ----------------------------------------------
    # REGISTER BLUEPRINTS
    # ----------------------------------------------

    from app.auth.routes import auth_bp
    from app.fields.routes import fields_bp
    from app.dashboard.routes import dashboard_bp
    from app.plant_id.routes import plant_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(fields_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(plant_bp)

    # ----------------------------------------------
    # CHANGE WEBSITE LANGUAGE
    # ----------------------------------------------

    @app.route("/set-language/<lang>")
    def set_language(lang):
        if lang in TRANSLATIONS:
            session["language"] = lang

        next_url = request.args.get("next") or request.referrer
        if next_url:
            return redirect(next_url)
        return redirect(url_for("dashboard.home") if current_user.is_authenticated else url_for("auth.login"))

    # ----------------------------------------------
    # ROOT URL
    # ----------------------------------------------

    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard.home"))

        return redirect(url_for("auth.login"))

    # ----------------------------------------------
    # CREATE TABLES AND SYNCHRONIZE DATABASE
    # ----------------------------------------------

    with app.app_context():
        db.create_all()
        _sync_sqlite_schema(app, db)

    return app
