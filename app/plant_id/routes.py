# -*- coding: utf-8 -*-
import os
from uuid import uuid4

from flask import (
    Blueprint,
    current_app,
    render_template,
    request,
    url_for,
)
from flask_login import login_required
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from app.services.hybrid_plant_service import HybridPlantIdentificationService
from app.services.plantnet_service import PlantNetService, allowed_file
from app.translations import get_current_language, tr

plant_bp = Blueprint(
    "plant_id",
    __name__,
    url_prefix="/plant-identification",
)


@plant_bp.route("/", methods=["GET", "POST"])
@login_required
def identify():
    result = None
    image_url = None
    error = None
    low_confidence = False
    fallback_reason = None
    is_configured = PlantNetService.is_configured()
    active_lang = get_current_language()

    if request.method == "POST":
        file = request.files.get("plant_image") or request.files.get("image")
        organ = request.form.get("organ", "auto")

        if not file or not file.filename:
            error = tr("no_image_selected_err", active_lang)
        elif not allowed_file(file.filename):
            error = tr("unsupported_image_err", active_lang)
        else:
            hybrid_result = HybridPlantIdentificationService.identify(
                file,
                organ=organ,
                lang=active_lang,
            )

            if hybrid_result.get("success"):
                upload_dir = os.path.join(
                    current_app.static_folder,
                    "uploads",
                    "plant_identification",
                )
                os.makedirs(upload_dir, exist_ok=True)
                filename = f"{uuid4().hex}_{secure_filename(file.filename)}"
                save_path = os.path.join(upload_dir, filename)
                try:
                    file.seek(0)
                    with Image.open(file.stream) as original:
                        rgb_img = original.convert("RGB")
                        rgb_img.save(save_path, format="JPEG", quality=90)
                    image_url = url_for(
                        "static",
                        filename=f"uploads/plant_identification/{filename}",
                    )
                except (UnidentifiedImageError, Exception) as exc:
                    current_app.logger.warning(f"Could not save preview image: {exc}")

                result = hybrid_result
                low_confidence = hybrid_result.get("low_confidence", False)
                fallback_reason = hybrid_result.get("fallback_reason")
            else:
                error = hybrid_result.get("error") or tr("plant_id_failed", active_lang)

    return render_template(
        "plant_id/identify.html",
        result=result,
        image_url=image_url,
        error=error,
        low_confidence=low_confidence,
        fallback_reason=fallback_reason,
        is_configured=is_configured,
    )
