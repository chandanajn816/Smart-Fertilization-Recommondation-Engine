from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import Field
from app.translations import tr

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def home():
    fields = Field.query.filter_by(user_id=current_user.id).order_by(Field.created_at.desc()).all()
    return render_template(
        "dashboard/home.html",
        fields=fields
    )


@dashboard_bp.route("/fields/<int:field_id>")
@login_required
def field_detail(field_id):
    field = Field.query.get_or_404(field_id)

    # Prevent cross-user access
    if field.user_id != current_user.id:
        flash(tr("no_permission_view_field"), "error")
        return redirect(url_for("dashboard.home"))

    latest_soil = field.soil_analyses[0] if field.soil_analyses else None

    return render_template(
        "dashboard/field_detail.html",
        field=field,
        latest_soil=latest_soil
    )