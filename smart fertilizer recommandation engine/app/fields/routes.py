import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app import db
from app.models import Field, SoilAnalysis, PlantIdentification
from app.services.plantnet_service import PlantNetService, allowed_file
from app.services.prediction_service import PredictionService

fields_bp = Blueprint("fields", __name__, url_prefix="/fields")


@fields_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_field():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        location = (request.form.get("location") or "").strip()
        area_str = (request.form.get("area") or "").strip()
        crop_type = (request.form.get("crop_type") or "").strip()

        # Current GPS coordinates are optional. They are supplied by the
        # browser only after the user grants location permission.
        latitude_str = (request.form.get("latitude") or "").strip()
        longitude_str = (request.form.get("longitude") or "").strip()
        latitude = None
        longitude = None

        # Validation
        errors = []
        if not name:
            errors.append("Field name is required.")
        if not location:
            errors.append("Location is required.")
        if not crop_type:
            errors.append("Crop name is required.")

        if latitude_str or longitude_str:
            try:
                latitude = float(latitude_str)
                longitude = float(longitude_str)
                if not (-90 <= latitude <= 90):
                    errors.append("Latitude must be between -90 and 90.")
                if not (-180 <= longitude <= 180):
                    errors.append("Longitude must be between -180 and 180.")
            except (ValueError, TypeError):
                errors.append("The GPS coordinates are invalid. Please use the location button again.")
                latitude = None
                longitude = None

        area = None
        try:
            area = float(area_str)
            if area <= 0:
                errors.append("Field area must be greater than 0.")
        except (ValueError, TypeError):
            errors.append("Field area must be a valid positive number.")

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

        flash(f"Field '{field.name}' created successfully!", "success")
        return redirect(url_for("dashboard.field_detail", field_id=field.id))

    return render_template("fields/add.html")


@fields_bp.route("/<int:field_id>/identify", methods=["GET", "POST"])
@login_required
def identify_crop(field_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash("You do not have permission to access this field.", "error")
        return redirect(url_for("dashboard.home"))

    identification_result = None
    is_configured = PlantNetService.is_configured()

    if request.method == "POST":
        if "image" not in request.files:
            flash("No image file was selected.", "error")
            return redirect(request.url)

        file = request.files["image"]
        if not file or file.filename == "":
            flash("Please choose an image file to upload.", "error")
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash("Invalid file format. Allowed formats: JPG, JPEG, PNG, WEBP, BMP.", "error")
            return redirect(request.url)

        # Call PlantNet service
        organ = request.form.get("organ", "auto")
        api_result = PlantNetService.identify_plant(file, organ=organ)

        if api_result.get("success"):
            best_match = api_result["best_match"]
            identification_result = api_result

            # Save uploaded image locally for visual verification
            saved_filename = None
            try:
                ext = file.filename.rsplit(".", 1)[1].lower()
                saved_filename = f"field_{field.id}_{uuid.uuid4().hex[:8]}.{ext}"
                file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], saved_filename)
                file.seek(0)
                file.save(file_path)
            except Exception as e:
                current_app.logger.warning(f"Could not save uploaded image locally: {e}")

            # Store in database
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
                f"Plant identified as '{best_match.get('common_name')}' with "
                f"{best_match.get('confidence_percent')}% confidence.",
                "success"
            )
        else:
            flash(api_result.get("error", "Plant identification failed."), "error")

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
        flash("You do not have permission to access this field.", "error")
        return redirect(url_for("dashboard.home"))

    new_crop = (request.form.get("crop_type") or "").strip()
    if not new_crop:
        flash("Crop name cannot be empty.", "error")
        return redirect(url_for("fields.identify_crop", field_id=field.id))

    field.crop_type = new_crop
    db.session.commit()

    flash(f"Field '{field.name}' crop updated to '{new_crop}'.", "success")
    return redirect(url_for("fields.enter_soil_data", field_id=field.id))


@fields_bp.route("/<int:field_id>/soil", methods=["GET", "POST"])
@login_required
def enter_soil_data(field_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash("You do not have permission to access this field.", "error")
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        # Raw form data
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

        # Parse and validate Nitrogen (0 - 300)
        try:
            nitrogen = float(n_str)
            if not (0 <= nitrogen <= 300):
                errors.append("Nitrogen (N) must be between 0 and 300 kg/ha.")
        except (ValueError, TypeError):
            errors.append("Nitrogen (N) must be a valid number.")

        # Parse and validate Phosphorus (0 - 150)
        try:
            phosphorus = float(p_str)
            if not (0 <= phosphorus <= 150):
                errors.append("Phosphorus (P) must be between 0 and 150 kg/ha.")
        except (ValueError, TypeError):
            errors.append("Phosphorus (P) must be a valid number.")

        # Parse and validate Potassium (0 - 250)
        try:
            potassium = float(k_str)
            if not (0 <= potassium <= 250):
                errors.append("Potassium (K) must be between 0 and 250 kg/ha.")
        except (ValueError, TypeError):
            errors.append("Potassium (K) must be a valid number.")

        # Parse and validate pH (3.0 - 11.0)
        try:
            ph = float(ph_str)
            if not (3.0 <= ph <= 11.0):
                errors.append("Soil pH must be between 3.0 and 11.0.")
        except (ValueError, TypeError):
            errors.append("Soil pH must be a valid number.")

        # Parse and validate Temperature (0 - 60 C)
        try:
            temperature = float(temp_str)
            if not (0 <= temperature <= 60):
                errors.append("Temperature must be between 0°C and 60°C.")
        except (ValueError, TypeError):
            errors.append("Temperature must be a valid number.")

        # Parse and validate Humidity (10 - 100%)
        try:
            humidity = float(hum_str)
            if not (10 <= humidity <= 100):
                errors.append("Humidity must be between 10% and 100%.")
        except (ValueError, TypeError):
            errors.append("Humidity must be a valid percentage.")

        # Parse and validate Moisture (5 - 100%)
        try:
            moisture = float(moist_str)
            if not (5 <= moisture <= 100):
                errors.append("Soil moisture must be between 5% and 100%.")
        except (ValueError, TypeError):
            errors.append("Soil moisture must be a valid percentage.")

        if not crop_type:
            errors.append("Crop type is required.")

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "fields/soil.html",
                field=field,
                form_data=request.form
            )

        # Run ML Fertilizer Recommendation
        prediction = PredictionService.predict_fertilizer(
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
            temperature=temperature,
            humidity=humidity,
            moisture=moisture,
            soil_type=soil_type,
            crop_type=crop_type,
            ph=ph
        )

        if not prediction.get("success"):
            flash(f"ML Recommendation engine error: {prediction.get('error')}", "error")
            return render_template("fields/soil.html", field=field, form_data=request.form)

        recommended_fertilizer = prediction["predicted_fertilizer"]
        confidence = prediction.get("confidence")

        # Save Soil Analysis record in database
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

        flash("Soil data recorded and fertilizer prediction generated successfully!", "success")
        return redirect(
            url_for("fields.view_recommendation", field_id=field.id, analysis_id=analysis.id)
        )

    # Prefill from latest soil analysis if available
    latest = field.soil_analyses[0] if field.soil_analyses else None
    return render_template("fields/soil.html", field=field, latest=latest)


@fields_bp.route("/<int:field_id>/recommendation/<int:analysis_id>")
@login_required
def view_recommendation(field_id, analysis_id):
    field = Field.query.get_or_404(field_id)
    if field.user_id != current_user.id:
        flash("You do not have permission to access this field.", "error")
        return redirect(url_for("dashboard.home"))

    analysis = SoilAnalysis.query.get_or_404(analysis_id)
    if analysis.field_id != field.id:
        flash("Soil analysis does not belong to this field.", "error")
        return redirect(url_for("dashboard.field_detail", field_id=field.id))

    # Re-compute detailed advisory and probability distribution
    prediction = PredictionService.predict_fertilizer(
        nitrogen=analysis.nitrogen,
        phosphorus=analysis.phosphorus,
        potassium=analysis.potassium,
        temperature=analysis.temperature,
        humidity=analysis.humidity,
        moisture=analysis.moisture,
        soil_type=analysis.soil_type,
        crop_type=analysis.crop_type,
        ph=analysis.ph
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
# --------------------------------------------------
# FARM LOCATION MAP
# --------------------------------------------------

@fields_bp.route("/<int:field_id>/map")
@login_required
def farm_map(field_id):
    field = Field.query.get_or_404(field_id)

    # Ensure users can only view their own farms
    if field.user_id != current_user.id:
        flash(
            "You do not have permission to access this farm.",
            "error"
        )
        return redirect(url_for("dashboard.home"))

    return render_template(
        "fields/farm_map.html",
        field=field
    )