import os
from flask import Flask, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()


def _sync_sqlite_schema(app, db_instance):
    """
    Safely adds missing columns to existing SQLite database tables
    without dropping or losing existing data.
    """
    from sqlalchemy import text

    with app.app_context():
        engine = db_instance.engine
        if "sqlite" in str(engine.url):
            with engine.connect() as conn:
                # Check fields columns
                field_cols = [
                    r[1]
                    for r in conn.execute(
                        text("PRAGMA table_info(fields)")
                    ).fetchall()
                ]
                if field_cols:
                    if "location" not in field_cols:
                        conn.execute(
                            text("ALTER TABLE fields ADD COLUMN location VARCHAR(150) DEFAULT ''")
                        )
                    if "area" not in field_cols:
                        conn.execute(
                            text("ALTER TABLE fields ADD COLUMN area FLOAT DEFAULT 1.0")
                        )
                    if "created_at" not in field_cols:
                        conn.execute(
                            text("ALTER TABLE fields ADD COLUMN created_at DATETIME")
                        )

                # Check soil_analyses columns
                soil_cols = [
                    r[1]
                    for r in conn.execute(
                        text("PRAGMA table_info(soil_analyses)")
                    ).fetchall()
                ]
                if soil_cols:
                    if "ph" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN ph FLOAT DEFAULT 6.5")
                        )
                    if "temperature" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN temperature FLOAT DEFAULT 25.0")
                        )
                    if "humidity" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN humidity FLOAT DEFAULT 60.0")
                        )
                    if "moisture" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN moisture FLOAT DEFAULT 40.0")
                        )
                    if "soil_type" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN soil_type VARCHAR(50) DEFAULT 'Loamy'")
                        )
                    if "crop_type" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN crop_type VARCHAR(100) DEFAULT ''")
                        )
                    if "recommended_fertilizer" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN recommended_fertilizer VARCHAR(100)")
                        )
                    if "confidence" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN confidence FLOAT")
                        )
                    if "created_at" not in soil_cols:
                        conn.execute(
                            text("ALTER TABLE soil_analyses ADD COLUMN created_at DATETIME")
                        )

                # Check users columns
                user_cols = [
                    r[1]
                    for r in conn.execute(
                        text("PRAGMA table_info(users)")
                    ).fetchall()
                ]
                if user_cols and "created_at" not in user_cols:
                    conn.execute(
                        text("ALTER TABLE users ADD COLUMN created_at DATETIME")
                    )

                conn.commit()


def create_app():
    app = Flask(__name__)

    # ---------------------------------------
    # Application configuration
    # ---------------------------------------
    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        "dev-secret-key-change-this"
    )

    os.makedirs(app.instance_path, exist_ok=True)

    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "sqlite:///fertilizer.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Image upload configuration
    upload_dir = os.path.join(app.root_path, "static", "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = upload_dir
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max

    # ---------------------------------------
    # Initialize extensions
    # ---------------------------------------
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "error"

    # ---------------------------------------
    # User loader
    # ---------------------------------------
    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    # ---------------------------------------
    # Register blueprints
    # ---------------------------------------
    from app.auth.routes import auth_bp
    from app.fields.routes import fields_bp
    from app.dashboard.routes import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(fields_bp)
    app.register_blueprint(dashboard_bp)

    # ---------------------------------------
    # Root URL
    # ---------------------------------------
    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard.home"))
        return redirect(url_for("auth.login"))

    # ---------------------------------------
    # Create database tables and sync schema
    # ---------------------------------------
    with app.app_context():
        db.create_all()
        _sync_sqlite_schema(app, db)

    return app