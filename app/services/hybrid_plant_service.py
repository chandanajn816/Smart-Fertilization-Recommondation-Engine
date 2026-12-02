# -*- coding: utf-8 -*-
"""
Hybrid Plant Identification Service
====================================
Automatic workflow:
  1. Validate uploaded file format and image integrity.
  2. Try Pl@ntNet API first.
  3. If Pl@ntNet succeeds, return enriched multilingual result.
  4. If Pl@ntNet fails or is unavailable (missing/invalid key, timeout, network error,
     rate limit, or not found), automatically fall back to the offline Local MobileNetV2 AI Model.
  5. Return predicted name (translated into EN/KN/TE/HI), scientific name (unchanged),
     category, confidence, top predictions, identification method, and low-confidence flag.
"""

import io
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from app.plant_translations import (
    infer_plant_category,
    translate_category,
    translate_plant_name,
)
from app.services.local_plant_model_service import (
    LOW_CONFIDENCE_THRESHOLD,
    LocalPlantModelService,
)
from app.services.plantnet_service import PlantNetService, allowed_file
from app.translations import get_current_language, tr


def _localize_prediction_item(item, lang):
    common_name = item.get("common_name", "")
    scientific_name = item.get("scientific_name", "")
    raw_category = item.get("category") or infer_plant_category(common_name, scientific_name)
    enriched = dict(item)
    enriched["localized_name"] = translate_plant_name(common_name, lang=lang, scientific_name=scientific_name)
    enriched["raw_category"] = raw_category
    enriched["category"] = translate_category(raw_category, lang=lang)
    return enriched


class HybridPlantIdentificationService:
    @classmethod
    def identify(cls, file_storage, organ="auto", lang=None):
        active_lang = lang or get_current_language()
        filename_raw = getattr(file_storage, "filename", None) if file_storage else None

        if not file_storage or not filename_raw:
            return {
                "success": False,
                "error_code": "no_file",
                "error": tr("no_image_selected_err", active_lang),
            }

        filename = secure_filename(filename_raw)
        if not allowed_file(filename):
            return {
                "success": False,
                "error_code": "unsupported_format",
                "error": tr("unsupported_image_err", active_lang),
            }

        # Validate image readability once before calling API or local model
        try:
            file_storage.seek(0)
            raw_bytes = file_storage.read()
            file_storage.seek(0)
            if not raw_bytes:
                return {
                    "success": False,
                    "error_code": "corrupted_image",
                    "error": tr("corrupted_image_err", active_lang),
                }
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.verify()
            file_storage.seek(0)
        except (UnidentifiedImageError, OSError, Exception):
            return {
                "success": False,
                "error_code": "corrupted_image",
                "error": tr("corrupted_image_err", active_lang),
            }

        # Step 1: Try Pl@ntNet API first
        plantnet_result = PlantNetService.identify_plant(file_storage, organ=organ)
        file_storage.seek(0)

        if plantnet_result.get("success"):
            best = _localize_prediction_item(plantnet_result["best_match"], active_lang)
            alts = [_localize_prediction_item(a, active_lang) for a in plantnet_result.get("alternatives", [])]
            top_predictions = [best] + alts
            low_conf = best.get("confidence_percent", 0.0) < 20.0
            return {
                "success": True,
                "method": "plantnet",
                "method_label": tr("method_plantnet", active_lang),
                "best_match": best,
                "alternatives": alts,
                "top_predictions": top_predictions,
                "low_confidence": low_conf,
                "fallback_used": False,
                "fallback_reason": None,
            }

        # Step 2: Pl@ntNet failed or unavailable -> Automatic Local MobileNetV2 fallback
        fallback_reason = plantnet_result.get("error", "Pl@ntNet API unavailable")
        local_result = LocalPlantModelService.identify_plant(file_storage, top_k=5)
        file_storage.seek(0)

        if local_result.get("success"):
            best = _localize_prediction_item(local_result["best_match"], active_lang)
            alts = [_localize_prediction_item(a, active_lang) for a in local_result.get("alternatives", [])]
            top_predictions = [_localize_prediction_item(p, active_lang) for p in local_result.get("top_predictions", [best] + alts)]
            low_conf = best.get("confidence_percent", 0.0) < LOW_CONFIDENCE_THRESHOLD
            return {
                "success": True,
                "method": "local_model",
                "method_label": tr("method_local_ai", active_lang),
                "best_match": best,
                "alternatives": alts,
                "top_predictions": top_predictions,
                "low_confidence": low_conf,
                "fallback_used": True,
                "fallback_reason": fallback_reason,
            }

        return {
            "success": False,
            "error_code": local_result.get("error_code", "identification_failed"),
            "error": local_result.get("error") or fallback_reason or tr("plant_id_failed", active_lang),
        }
