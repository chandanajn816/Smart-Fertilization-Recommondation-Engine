import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user

from app import db
from app.models import Field, SoilAnalysis, PlantIdentification
from app.services.hybrid_plant_service import HybridPlantIdentificationService
from app.services.plantnet_service import PlantNetService, allowed_file
from app.services.prediction_service import PredictionService
from app.translations import tr, get_current_language

fields_bp = Blueprint("fields", __name__, url_prefix="/fields")


@fields_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_field():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        location = (request.form.get("location") or "").strip()
        area_str = (request.form.get("area") or "").strip()
        crop_type = (request.form.get("crop_type") or "").strip()

        latitude_str = (request.form.get("latitude") or "").strip()
        longitude_str = (request.form.get("longitude") or "").strip()
        latitude = None
        longitude = None

        errors = []
        if not name:
            errors.append(tr("field_name_required"))
        if not location:
            errors.append(tr("location_required"))
        if not crop_type:
            errors.append(tr("crop_name_required"))

        if latitude_str or longitude_str:
            try:
                latitude = float(latitude_str)
                longitude = float(longitude_str)
                if not (-90 <= latitude <= 90):
                    errors.append(tr("lat_range_error"))
                if not (-180 <= longitude <= 180):
                    errors.append(tr("lon_range_error"))
            except (ValueError, TypeError):
                errors.append(tr("gps_invalid_error"))
                latitude = None
                longitude = None

        area = None
        try:
            area = float(area_str)
            if area <= 0:
                errors.append(tr("area_gt_zero"))
        except (ValueError, TypeError):
            errors.append(tr("area_valid_number"))

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "fields/add.html",
                name=name,
                location=location,
                area=area_str,
                crop_type=crop_type,
                latitude=latitude_str,
                longitude=longitude_str
            )

        field = Field(
            name=name,
            location=location,
            area=area,
            crop_type=crop_type,
            latitude=latitude,
            longitude=longitude,
            user_id=current_user.id
        )

        db.session.add(field)
        db.session.commit()

        flash(tr("field_created_success", name=field.name), "success")
        return redirect(url_for("dashboard.field_detail", field_id=field.id))

    return render_template("fields/add.html")


@fields_bp.route("/<int:field_id>/identify", methods=["GET", "POST"])
@login_required
def identify_crop(field_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash(tr("no_permission_access_field"), "error")
        return redirect(url_for("dashboard.home"))

    identification_result = None
    is_configured = PlantNetService.is_configured()
    active_lang = get_current_language()

    if request.method == "POST":
        if "image" not in request.files:
            flash(tr("no_image_selected"), "error")
            return redirect(request.url)

        file = request.files["image"]
        if not file or file.filename == "":
            flash(tr("choose_image_upload"), "error")
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash(tr("invalid_image_format"), "error")
            return redirect(request.url)

        organ = request.form.get("organ", "auto")
        api_result = HybridPlantIdentificationService.identify(
            file,
            organ=organ,
            lang=active_lang,
        )

        if api_result.get("success"):
            best_match = api_result["best_match"]
            identification_result = api_result

            saved_filename = None
            try:
                ext = file.filename.rsplit(".", 1)[1].lower()
                saved_filename = f"field_{field.id}_{uuid.uuid4().hex[:8]}.{ext}"
                file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], saved_filename)
                file.seek(0)
                file.save(file_path)
            except Exception as e:
                current_app.logger.warning(f"Could not save uploaded image locally: {e}")

            plant_id_record = PlantIdentification(
                field_id=field.id,
                image_filename=saved_filename,
                scientific_name=best_match.get("scientific_name"),
                common_names=", ".join(best_match.get("all_common_names", [])) or best_match.get("common_name"),
                confidence=best_match.get("score")
            )
            db.session.add(plant_id_record)
            db.session.commit()

            flash(
                tr(
                    "plant_identified_flash",
                    name=best_match.get("localized_name") or best_match.get("common_name"),
                    confidence=best_match.get("confidence_percent"),
                    method=api_result.get("method_label"),
                ),
                "success"
            )
        else:
            flash(api_result.get("error", tr("plant_id_failed")), "error")

    return render_template(
        "fields/identify.html",
        field=field,
        identification_result=identification_result,
        is_configured=is_configured
    )


@fields_bp.route("/<int:field_id>/update_crop", methods=["POST"])
@login_required
def update_crop(field_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash(tr("no_permission_access_field"), "error")
        return redirect(url_for("dashboard.home"))

    new_crop = (request.form.get("crop_type") or "").strip()
    if not new_crop:
        flash(tr("crop_empty_error"), "error")
        return redirect(url_for("fields.identify_crop", field_id=field.id))

    field.crop_type = new_crop
    db.session.commit()

    flash(tr("field_crop_updated", field=field.name, crop=new_crop), "success")
    return redirect(url_for("fields.enter_soil_data", field_id=field.id))


@fields_bp.route("/<int:field_id>/soil", methods=["GET", "POST"])
@login_required
def enter_soil_data(field_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash(tr("no_permission_access_field"), "error")
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        n_str = request.form.get("nitrogen", "").strip()
        p_str = request.form.get("phosphorus", "").strip()
        k_str = request.form.get("potassium", "").strip()
        ph_str = request.form.get("ph", "").strip()
        temp_str = request.form.get("temperature", "").strip()
        hum_str = request.form.get("humidity", "").strip()
        moist_str = request.form.get("moisture", "").strip()
        soil_type = request.form.get("soil_type", "Loamy").strip()
        crop_type = request.form.get("crop_type", field.crop_type).strip()

        errors = []

        try:
            nitrogen = float(n_str)
            if not (0 <= nitrogen <= 300):
                errors.append(tr("n_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("n_valid_error"))

        try:
            phosphorus = float(p_str)
            if not (0 <= phosphorus <= 150):
                errors.append(tr("p_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("p_valid_error"))

        try:
            potassium = float(k_str)
            if not (0 <= potassium <= 250):
                errors.append(tr("k_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("k_valid_error"))

        try:
            ph = float(ph_str)
            if not (3.0 <= ph <= 11.0):
                errors.append(tr("ph_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("ph_valid_error"))

        try:
            temperature = float(temp_str)
            if not (0 <= temperature <= 60):
                errors.append(tr("temp_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("temp_valid_error"))

        try:
            humidity = float(hum_str)
            if not (10 <= humidity <= 100):
                errors.append(tr("humidity_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("humidity_valid_error"))

        try:
            moisture = float(moist_str)
            if not (5 <= moisture <= 100):
                errors.append(tr("moisture_range_error"))
        except (ValueError, TypeError):
            errors.append(tr("moisture_valid_error"))

        if not crop_type:
            errors.append(tr("crop_type_required"))

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "fields/soil.html",
                field=field,
                form_data=request.form
            )

        prediction = PredictionService.predict_fertilizer(
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
            temperature=temperature,
            humidity=humidity,
            moisture=moisture,
            soil_type=soil_type,
            crop_type=crop_type,
            ph=ph,
            lang=get_current_language(),
        )

        if not prediction.get("success"):
            flash(tr("ml_engine_error", error=prediction.get("error")), "error")
            return render_template("fields/soil.html", field=field, form_data=request.form)

        recommended_fertilizer = prediction["predicted_fertilizer"]
        confidence = prediction.get("confidence")

        analysis = SoilAnalysis(
            field_id=field.id,
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
            ph=ph,
            temperature=temperature,
            humidity=humidity,
            moisture=moisture,
            soil_type=soil_type,
            crop_type=crop_type,
            recommended_fertilizer=recommended_fertilizer,
            confidence=confidence
        )

        db.session.add(analysis)
        db.session.commit()

        flash(tr("soil_recorded_success"), "success")
        return redirect(
            url_for("fields.view_recommendation", field_id=field.id, analysis_id=analysis.id)
        )

    latest = field.soil_analyses[0] if field.soil_analyses else None
    return render_template("fields/soil.html", field=field, latest=latest)


@fields_bp.route("/<int:field_id>/recommendation/<int:analysis_id>")
@login_required
def view_recommendation(field_id, analysis_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash(tr("no_permission_access_field"), "error")
        return redirect(url_for("dashboard.home"))

    analysis = SoilAnalysis.query.get_or_404(analysis_id)
    if analysis.field_id != field.id:
        flash(tr("soil_not_belong_field"), "error")
        return redirect(url_for("dashboard.field_detail", field_id=field.id))

    prediction = PredictionService.predict_fertilizer(
        nitrogen=analysis.nitrogen,
        phosphorus=analysis.phosphorus,
        potassium=analysis.potassium,
        temperature=analysis.temperature,
        humidity=analysis.humidity,
        moisture=analysis.moisture,
        soil_type=analysis.soil_type,
        crop_type=analysis.crop_type,
        ph=analysis.ph,
        lang=get_current_language(),
    )

    return render_template(
        "fields/recommendation.html",
        field=field,
        analysis=analysis,
        prediction=prediction
    )


@fields_bp.route("/crop")
@login_required
def crop_selection():
    return render_template("fields/crop.html")


@fields_bp.route("/<int:field_id>/map")
@login_required
def farm_map(field_id):
    field = Field.query.get_or_404(field_id)

    if field.user_id != current_user.id:
        flash(tr("no_permission_access_farm"), "error")
        return redirect(url_for("dashboard.home"))

    return render_template(
        "fields/farm_map.html",
        field=field
    )