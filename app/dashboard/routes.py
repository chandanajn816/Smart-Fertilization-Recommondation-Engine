from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Field

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def home():
    fields = Field.query.filter_by(user_id=current_user.id).all()
    return render_template(
        "dashboard/home.html",
        fields=fields
    )


@dashboard_bp.route("/fields/<int:field_id>")
@login_required
def field_detail(field_id):
    field = Field.query.get_or_404(field_id)
    return render_template(
        "dashboard/field_detail.html",
        field=field
    )