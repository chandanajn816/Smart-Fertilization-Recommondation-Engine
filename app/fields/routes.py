from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app import db
from app.models import Field


fields_bp = Blueprint("fields", __name__, url_prefix="/fields")


@fields_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_field():

    if request.method == "POST":
        name = request.form.get("name")
        crop_type = request.form.get("crop_type")

        if not name or not crop_type:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("fields.add_field"))

        field = Field(
            name=name,
            crop_type=crop_type,
            user_id=current_user.id
        )

        db.session.add(field)
        db.session.commit()

        flash("Field added successfully.", "success")

        return redirect(url_for("dashboard.home"))

    return render_template("fields/add.html")
@fields_bp.route("/crop")
@login_required
def crop_selection():
    return render_template("fields/crop.html")