import re
from urllib.parse import urlparse
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user

from app import db, bcrypt
from app.models import User, Field, SoilAnalysis, PlantIdentification
from app.translations import tr, get_current_language, SUPPORTED_LANGUAGES

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_safe_redirect_url(target):
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(target)
    return (test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc) or not test_url.netloc


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash(tr("provide_email_password"), "error")
            return render_template("auth/login.html", email=email)

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            saved_lang = session.get("language")
            login_user(user)
            if saved_lang:
                session["language"] = saved_lang
            flash(tr("welcome_back_user", name=user.name), "success")
            next_page = request.args.get("next")
            if next_page and is_safe_redirect_url(next_page):
                return redirect(next_page)
            return redirect(url_for("dashboard.home"))

        flash(tr("invalid_credentials"), "error")
        return render_template("auth/login.html", email=email)

    return render_template("auth/login.html")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not name or not email or not password:
            flash(tr("all_fields_required"), "error")
            return render_template("auth/signup.html", name=name, email=email)

        if not EMAIL_REGEX.match(email):
            flash(tr("invalid_email"), "error")
            return render_template("auth/signup.html", name=name, email=email)

        if len(password) < 6:
            flash(tr("password_min_length"), "error")
            return render_template("auth/signup.html", name=name, email=email)

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash(tr("email_already_registered"), "error")
            return redirect(url_for("auth.login"))

        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

        user = User(
            name=name,
            email=email,
            password=hashed_password
        )

        db.session.add(user)
        db.session.commit()

        flash(tr("account_created"), "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/signup.html")


@auth_bp.route("/profile")
@login_required
def profile():
    field_ids = [f.id for f in Field.query.filter_by(user_id=current_user.id).all()]
    soil_count = SoilAnalysis.query.filter(SoilAnalysis.field_id.in_(field_ids)).count() if field_ids else 0
    plant_count = PlantIdentification.query.filter(PlantIdentification.field_id.in_(field_ids)).count() if field_ids else 0
    current_lang = get_current_language()
    return render_template(
        "auth/profile.html",
        total_fields=len(field_ids),
        soil_count=soil_count,
        plant_count=plant_count,
        preferred_language_name=SUPPORTED_LANGUAGES.get(current_lang, "English"),
    )


@auth_bp.route("/logout")
@login_required
def logout():
    saved_lang = session.get("language")
    logout_user()
    if saved_lang:
        session["language"] = saved_lang
    flash(tr("logout_success"), "success")
    return redirect(url_for("auth.login"))