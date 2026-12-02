import os
import joblib
import pandas as pd
import numpy as np

FERTILIZER_DATABASE = {
    "Urea": {
        "npk_ratio": "46-0-0",
        "primary_nutrient": "High Nitrogen (46%)",
        "best_for": "Promoting vigorous vegetative growth, leafy development, and chlorophyll synthesis.",
        "application_tips": "Apply in split doses (basal and top dressing) to avoid nitrogen leaching. Water the soil lightly after application."
    },
    "DAP": {
        "npk_ratio": "18-46-0",
        "primary_nutrient": "High Phosphorus (46% P2O5) + Nitrogen (18%)",
        "best_for": "Root development, early seedling vigor, and strong plant establishment.",
        "application_tips": "Best applied at planting or sowing time near the root zone. Ensure adequate soil moisture."
    },
    "14-35-14": {
        "npk_ratio": "14-35-14",
        "primary_nutrient": "Phosphorus-Rich Balanced NPK",
        "best_for": "Promoting root architecture, flowering, and balanced vegetative strength.",
        "application_tips": "Ideal for basal application during initial field preparation or early growth stages."
    },
    "28-28": {
        "npk_ratio": "28-28-0",
        "primary_nutrient": "High Nitrogen & High Phosphorus (1:1 Ratio)",
        "best_for": "Stimulating both rapid canopy growth and root development simultaneously.",
        "application_tips": "Effective during active vegetative growth and pre-flowering stages."
    },
    "17-17-17": {
        "npk_ratio": "17-17-17",
        "primary_nutrient": "Even Complex (1:1:1 NPK Balance)",
        "best_for": "General maintenance, balanced vegetative growth, flowering, and grain/fruit filling.",
        "application_tips": "Can be applied throughout the crop growth cycle as both basal and secondary dressing."
    },
    "20-20": {
        "npk_ratio": "20-20-0",
        "primary_nutrient": "Balanced Nitrogen & Phosphorus",
        "best_for": "Crops in soils with sufficient natural potassium but needing N and P boost.",
        "application_tips": "Incorporate evenly into the topsoil prior to sowing or during early inter-cultivation."
    },
    "10-26-26": {
        "npk_ratio": "10-26-26",
        "primary_nutrient": "High Phosphorus & High Potassium",
        "best_for": "Root enlargement, drought tolerance, disease resistance, and fruit/grain quality.",
        "application_tips": "Recommended at flowering and fruit setting stages to enhance yield weight and shelf life."
    }
}

CROP_SYNONYMS = {
    "rice": "Paddy",
    "paddy": "Paddy",
    "corn": "Maize",
    "maize": "Maize",
    "wheat": "Wheat",
    "cotton": "Cotton",
    "sugarcane": "Sugarcane",
    "tobacco": "Tobacco",
    "barley": "Barley",
    "millet": "Millets",
    "millets": "Millets",
    "ragi": "Millets",
    "pulses": "Pulses",
    "pulse": "Pulses",
    "beans": "Pulses",
    "lentil": "Pulses",
    "groundnut": "Ground Nuts",
    "groundnuts": "Ground Nuts",
    "peanut": "Ground Nuts",
    "peanuts": "Ground Nuts",
    "ground nuts": "Ground Nuts",
    "oil seeds": "Oil seeds",
    "oilseeds": "Oil seeds",
    "mustard": "Oil seeds",
    "sunflower": "Oil seeds",
    "soybean": "Oil seeds"
}


class PredictionService:
    _model_artifact = None

    @classmethod
    def get_model_path(cls):
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        return os.path.join(project_root, "ml", "models", "fertilizer_model.joblib")

    @classmethod
    def load_model(cls):
        if cls._model_artifact is not None:
            return cls._model_artifact

        model_path = cls.get_model_path()
        if not os.path.exists(model_path):
            # Attempt to train if model file is missing
            try:
                from ml.train_model import train_and_evaluate
                cls._model_artifact, _ = train_and_evaluate()
                return cls._model_artifact
            except Exception as e:
                raise FileNotFoundError(f"Model file not found at {model_path} and auto-training failed: {e}")

        cls._model_artifact = joblib.load(model_path)
        return cls._model_artifact

    @classmethod
    def normalize_crop_name(cls, crop_name):
        if not crop_name:
            return "Maize"
        normalized = crop_name.strip().lower()
        return CROP_SYNONYMS.get(normalized, crop_name.strip().capitalize())

    @classmethod
    def evaluate_ph(cls, ph, lang="en"):
        from app.translations import PH_TRANSLATIONS

        lang_map = PH_TRANSLATIONS.get(lang, {})
        if ph < 5.5:
            return {
                "status": lang_map.get("acidic_status", "Acidic (Low pH)"),
                "color": "danger",
                "notes": lang_map.get(
                    "acidic_notes",
                    "Soil pH is low (strongly acidic). Phosphorus and potassium availability "
                    "may be restricted. Consider applying agricultural lime (calcium carbonate) "
                    "or dolomite to raise soil pH."
                )
            }
        elif 5.5 <= ph <= 7.5:
            return {
                "status": lang_map.get("optimal_status", "Optimal (Neutral to Slightly Acidic)"),
                "color": "success",
                "notes": lang_map.get(
                    "optimal_notes",
                    "Soil pH is in the optimal range (5.5 - 7.5) for nutrient uptake. Most primary "
                    "and secondary nutrients are readily available for the plant."
                )
            }
        else:
            return {
                "status": lang_map.get("alkaline_status", "Alkaline (High pH)"),
                "color": "warning",
                "notes": lang_map.get(
                    "alkaline_notes",
                    "Soil pH is high (alkaline). Micronutrient availability (iron, zinc, manganese) "
                    "may be reduced. Consider incorporating organic manure, compost, or gypsum to "
                    "buffer pH levels."
                )
            }

    @classmethod
    def predict_fertilizer(cls, nitrogen, phosphorus, potassium, temperature,
                           humidity, moisture, soil_type="Loamy", crop_type="Maize", ph=6.5, lang=None):
        """
        Runs the trained machine learning pipeline to recommend the optimal fertilizer.
        """
        try:
            from app.translations import FERTILIZER_INFO_TRANSLATIONS, get_current_language

            active_lang = lang or get_current_language()
            artifact = cls.load_model()
            pipeline = artifact["pipeline"]

            norm_crop = cls.normalize_crop_name(crop_type)
            norm_soil = soil_type.strip().capitalize() if soil_type else "Loamy"

            # Create input DataFrame matching training feature columns
            input_df = pd.DataFrame([{
                "Temparature": float(temperature),
                "Humidity": float(humidity),
                "Moisture": float(moisture),
                "Soil Type": norm_soil,
                "Crop Type": norm_crop,
                "Nitrogen": float(nitrogen),
                "Potassium": float(potassium),
                "Phosphorous": float(phosphorus)
            }])

            # Predict
            predicted_class = pipeline.predict(input_df)[0]

            # Predict probabilities if supported
            probabilities = {}
            confidence = 1.0
            if hasattr(pipeline, "predict_proba"):
                probs = pipeline.predict_proba(input_df)[0]
                classes = pipeline.classes_
                for cls_name, prob in zip(classes, probs):
                    probabilities[cls_name] = round(float(prob) * 100, 2)
                confidence = float(np.max(probs))

            # Retrieve fertilizer knowledge info and localize if needed
            base_info = FERTILIZER_INFO_TRANSLATIONS.get(active_lang, {}).get(predicted_class)
            english_info = FERTILIZER_DATABASE.get(predicted_class, {
                "npk_ratio": "Standard",
                "primary_nutrient": "Targeted Nutrients",
                "best_for": "Nutrient replenishment based on current soil parameters.",
                "application_tips": "Follow manufacturer guidelines and local agricultural extension advice."
            })
            info = dict(english_info)
            if base_info:
                info.update(base_info)

            ph_info = cls.evaluate_ph(float(ph), lang=active_lang)

            return {
                "success": True,
                "predicted_fertilizer": predicted_class,
                "confidence": round(confidence, 4),
                "confidence_percent": round(confidence * 100, 1),
                "normalized_crop": norm_crop,
                "soil_type": norm_soil,
                "fertilizer_info": info,
                "ph_analysis": ph_info,
                "probabilities": sorted(
                    [{"fertilizer": k, "probability": v} for k, v in probabilities.items()],
                    key=lambda x: x["probability"],
                    reverse=True
                )
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Prediction failed: {str(e)}"
            }
