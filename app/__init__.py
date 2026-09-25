import os

from flask import Flask, redirect
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()


def create_app():
    app = Flask(__name__)

    # ---------------------------------------
    # Application configuration
    # ---------------------------------------

    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        "dev-secret-key-change-this"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "sqlite:///fertilizer.db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ---------------------------------------
    # Initialize extensions
    # ---------------------------------------

    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    login_manager.login_view = "auth.login"

    # ---------------------------------------
    # User loader
    # ---------------------------------------

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User

        return db.session.get(User, int(user_id))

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
        return redirect("/auth/login")

    # ---------------------------------------
    # Create database tables
    # ---------------------------------------

    with app.app_context():
        db.create_all()

    return app