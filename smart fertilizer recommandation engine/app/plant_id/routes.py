
import os
from uuid import uuid4

from flask import (
    Blueprint,
    render_template,
    request,
    current_app,
    url_for,
)
from flask_login import login_required
from werkzeug.utils import secure_filename
from PIL import Image, UnidentifiedImageError

import torch
from transformers import AutoImageProcessor, AutoModelForImageClassification


plant_bp = Blueprint(
    "plant_id",
    __name__,
    url_prefix="/plant-identification",
)

MODEL_ID = "domai-tb/OpenPlants-Identification-ViT-Base-Patch16-224"

_model = None
_processor = None

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def load_model():
    """Load the model once and reuse it for later predictions."""
    global _model, _processor

    if _model is None or _processor is None:
        current_app.logger.info("Loading plant identification model...")

        _processor = AutoImageProcessor.from_pretrained(MODEL_ID)
        _model = AutoModelForImageClassification.from_pretrained(MODEL_ID)
        _model.eval()

        current_app.logger.info("Plant identification model loaded.")

    return _processor, _model


@plant_bp.route("/", methods=["GET", "POST"])
@login_required
def identify():
    result = None
    image_url = None
    error = None
    low_confidence = False

    if request.method == "POST":
        file = request.files.get("plant_image")

        if not file or not file.filename:
            error = "Please take a photo or upload a plant image."

        elif not allowed_file(file.filename):
            error = "Please upload a JPG, JPEG, PNG, or WEBP image."

        else:
            upload_dir = os.path.join(
                current_app.static_folder,
                "uploads",
                "plant_identification",
            )
            os.makedirs(upload_dir, exist_ok=True)

            filename = (
                f"{uuid4().hex}_"
                f"{secure_filename(file.filename)}"
            )
            path = os.path.join(upload_dir, filename)

            try:
                # Read and validate the image.
                with Image.open(file.stream) as original:
                    image = original.convert("RGB")

                # Save a copy so the uploaded image can be displayed.
                image.save(path, format="JPEG", quality=90)

                image_url = url_for(
                    "static",
                    filename=f"uploads/plant_identification/{filename}",
                )

                # Load the model and prepare the image.
                processor, model = load_model()
                inputs = processor(
                    images=image,
                    return_tensors="pt",
                )

                # Run prediction.
                with torch.inference_mode():
                    outputs = model(**inputs)
                    logits = outputs.logits
                    probabilities = torch.softmax(logits, dim=-1)[0]

                    count = min(3, probabilities.shape[0])
                    scores, indices = torch.topk(
                        probabilities,
                        k=count,
                    )

                predictions = []

                for score, index in zip(
                    scores.tolist(),
                    indices.tolist(),
                ):
                    label_id = int(index)
                    label = model.config.id2label.get(
                        label_id,
                        str(label_id),
                    )

                    predictions.append({
                        "name": str(label).replace("_", " ").strip(),
                        "confidence": round(float(score) * 100, 2),
                    })

                # Always display the model's top predictions.
                # These are possible matches, not guaranteed identifications.
                result = predictions

                if predictions and predictions[0]["confidence"] < 20:
                    low_confidence = True

            except UnidentifiedImageError:
                error = "The uploaded file is not a readable image."

            except Exception as exc:
                current_app.logger.exception(
                    "Plant identification failed"
                )
                error = (
                    "Plant identification failed. "
                    f"Technical details: {str(exc)[:250]}"
                )

    return render_template(
        "plant_id/identify.html",
        result=result,
        image_url=image_url,
        error=error,
        low_confidence=low_confidence,
    )
