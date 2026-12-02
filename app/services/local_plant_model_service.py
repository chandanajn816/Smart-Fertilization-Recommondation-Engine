# -*- coding: utf-8 -*-
"""
Offline Local Plant, Fruit, and Vegetable AI Classification Service
====================================================================
Loads the locally trained MobileNetV2 checkpoint (ml/models/plant_classifier.pth)
and class mappings (ml/models/plant_class_mappings.json) without any internet connection.
"""

import io
import json
import os
from PIL import Image, UnidentifiedImageError
import torch
import torch.nn as nn
from torchvision import transforms
from torchvision.models import mobilenet_v2
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}
LOW_CONFIDENCE_THRESHOLD = 50.0  # percent


def allowed_plant_image(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def build_mobilenet_classifier_head(in_features, num_classes, head_type="linear"):
    if head_type == "mlp_512":
        return nn.Sequential(
            nn.Dropout(p=0.3),
            nn.Linear(in_features, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.25),
            nn.Linear(512, num_classes),
        )
    return nn.Sequential(
        nn.Dropout(p=0.3),
        nn.Linear(in_features, num_classes),
    )


class LocalPlantModelService:
    _model = None
    _class_names = None
    _class_metadata = None
    _transform = None

    @classmethod
    def get_model_path(cls):
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        return os.path.join(project_root, "ml", "models", "plant_classifier.pth")

    @classmethod
    def get_mappings_path(cls):
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        return os.path.join(project_root, "ml", "models", "plant_class_mappings.json")

    @classmethod
    def is_available(cls):
        return os.path.exists(cls.get_model_path())

    @classmethod
    def load_model(cls):
        if cls._model is not None:
            return cls._model, cls._class_names, cls._class_metadata, cls._transform

        model_path = cls.get_model_path()
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Local plant classification model not found at {model_path}. "
                "Run 'python ml/train_plant_model.py' to train it."
            )

        checkpoint = torch.load(model_path, map_location="cpu", weights_only=True)
        class_names = checkpoint["class_names"]
        class_metadata = checkpoint.get("class_metadata", {})

        # Fallback to class mappings JSON if metadata omitted
        if not class_metadata and os.path.exists(cls.get_mappings_path()):
            with open(cls.get_mappings_path(), "r", encoding="utf-8") as f:
                mappings = json.load(f)
                class_metadata = mappings.get("class_metadata", {})

        img_size = int(checkpoint.get("img_size", 224))
        head_type = checkpoint.get("head_type", "linear")
        model = mobilenet_v2(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier = build_mobilenet_classifier_head(
            in_features, len(class_names), head_type=head_type
        )
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()

        cls._transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(img_size),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])
        cls._model = model
        cls._class_names = class_names
        cls._class_metadata = class_metadata
        return cls._model, cls._class_names, cls._class_metadata, cls._transform

    @classmethod
    def identify_plant(cls, file_storage, top_k=5):
        """
        Identify plant, fruit, or vegetable offline using the locally trained MobileNetV2 model.
        """
        filename_raw = getattr(file_storage, "filename", None) if file_storage else None
        if not file_storage or not filename_raw:
            return {
                "success": False,
                "error_code": "no_file",
                "error": "No image file provided."
            }

        filename = secure_filename(filename_raw)
        if not allowed_plant_image(filename):
            return {
                "success": False,
                "error_code": "unsupported_format",
                "error": f"Unsupported image format. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            }

        try:
            file_storage.seek(0)
            file_bytes = file_storage.read()
            file_storage.seek(0)
            if not file_bytes:
                return {
                    "success": False,
                    "error_code": "corrupted_image",
                    "error": "The uploaded image file is empty."
                }

            with Image.open(io.BytesIO(file_bytes)) as img:
                rgb_image = img.convert("RGB")

            model, class_names, class_metadata, transform = cls.load_model()
            tensor = transform(rgb_image).unsqueeze(0)

            with torch.inference_mode():
                logits = model(tensor)
                probabilities = torch.softmax(logits, dim=-1)[0]
                k = min(top_k, len(class_names))
                scores, indices = torch.topk(probabilities, k=k)

            predictions = []
            for score, idx in zip(scores.tolist(), indices.tolist()):
                name = class_names[int(idx)]
                meta = class_metadata.get(name, {})
                pct = round(float(score) * 100, 2)
                predictions.append({
                    "common_name": name,
                    "all_common_names": [name],
                    "scientific_name": meta.get("scientific_name", ""),
                    "full_scientific_name": meta.get("scientific_name", ""),
                    "category": meta.get("category", "Plant / Crop"),
                    "family": "",
                    "genus": meta.get("scientific_name", "").split(" ")[0] if meta.get("scientific_name") else "",
                    "score": float(score),
                    "confidence_percent": pct,
                })

            best_match = predictions[0]
            alternatives = predictions[1:]
            low_confidence = best_match["confidence_percent"] < LOW_CONFIDENCE_THRESHOLD

            return {
                "success": True,
                "method": "local_model",
                "best_match": best_match,
                "alternatives": alternatives,
                "top_predictions": predictions,
                "low_confidence": low_confidence,
            }

        except (UnidentifiedImageError, OSError):
            return {
                "success": False,
                "error_code": "corrupted_image",
                "error": "The uploaded file is corrupted or not a readable image."
            }
        except Exception as e:
            return {
                "success": False,
                "error_code": "local_model_error",
                "error": f"Local AI model error: {str(e)}"
            }
