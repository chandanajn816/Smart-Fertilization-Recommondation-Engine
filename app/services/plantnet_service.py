import os
import requests
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


class PlantNetService:
    API_URL = "https://my-api.plantnet.org/v2/identify/all"

    @classmethod
    def get_api_key(cls):
        return os.getenv("PLANTNET_API_KEY", "").strip()

    @classmethod
    def is_configured(cls):
        key = cls.get_api_key()
        return bool(key and key != "your_plantnet_api_key_here")

    @classmethod
    def identify_plant(cls, file_storage, organ="auto"):
        """
        Sends an image to the Pl@ntNet API for botanical identification.

        :param file_storage: Werkzeug FileStorage or file-like object
        :param organ: Plant organ ('leaf', 'flower', 'fruit', 'bark', 'auto')
        :return: dict with 'success', 'best_match', 'alternatives', and/or 'error'
        """
        if not file_storage or not file_storage.filename:
            return {
                "success": False,
                "error": "No image file provided. Please choose a plant photo."
            }

        filename = secure_filename(file_storage.filename)
        if not allowed_file(filename):
            return {
                "success": False,
                "error": (
                    f"Unsupported image format. Allowed formats: "
                    f"{', '.join(sorted(ALLOWED_EXTENSIONS))}"
                )
            }

        api_key = cls.get_api_key()
        if not api_key or api_key == "your_plantnet_api_key_here":
            return {
                "success": False,
                "error": (
                    "Pl@ntNet API key is not configured. "
                    "Please set PLANTNET_API_KEY in your .env file."
                ),
                "missing_api_key": True
            }

        try:
            # Read file bytes
            file_storage.seek(0)
            file_bytes = file_storage.read()
            if not file_bytes:
                return {
                    "success": False,
                    "error": "The uploaded image file is empty."
                }

            mime_type = file_storage.mimetype or "image/jpeg"

            # Pl@ntNet API endpoint & payload
            params = {
                "api-key": api_key
            }
            files = [
                ("images", (filename, file_bytes, mime_type))
            ]
            data = {
                "organs": [organ]
            }

            response = requests.post(
                cls.API_URL,
                params=params,
                files=files,
                data=data,
                timeout=15
            )

            if response.status_code == 200:
                payload = response.json()
                results = payload.get("results", [])

                if not results:
                    return {
                        "success": False,
                        "error": "No matching plant species could be identified from this image."
                    }

                parsed_results = []
                for item in results:
                    species_info = item.get("species", {})
                    common_names = species_info.get("commonNames", [])
                    common_name = common_names[0] if common_names else species_info.get("scientificNameWithoutAuthor", "Unknown")
                    score = float(item.get("score", 0.0))

                    parsed_results.append({
                        "common_name": common_name,
                        "all_common_names": common_names,
                        "scientific_name": species_info.get("scientificNameWithoutAuthor", ""),
                        "full_scientific_name": species_info.get("scientificName", ""),
                        "family": species_info.get("family", {}).get("scientificNameWithoutAuthor", ""),
                        "genus": species_info.get("genus", {}).get("scientificNameWithoutAuthor", ""),
                        "score": score,
                        "confidence_percent": round(score * 100, 2)
                    })

                best_match = parsed_results[0]
                alternatives = parsed_results[1:5]

                return {
                    "success": True,
                    "best_match": best_match,
                    "alternatives": alternatives,
                    "raw_count": len(results)
                }

            elif response.status_code == 404:
                return {
                    "success": False,
                    "error": "No matching plant found. Try a clearer close-up photograph of a leaf or flower."
                }
            elif response.status_code in (401, 403):
                return {
                    "success": False,
                    "error": "Invalid or unauthorized Pl@ntNet API key. Please check your PLANTNET_API_KEY in .env."
                }
            elif response.status_code == 429:
                return {
                    "success": False,
                    "error": "Pl@ntNet API rate limit reached. Please try again later."
                }
            else:
                return {
                    "success": False,
                    "error": f"Pl@ntNet API returned status {response.status_code}: {response.text[:120]}"
                }

        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Pl@ntNet API request timed out. Please check your internet connection."
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"Could not connect to Pl@ntNet API: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"An unexpected error occurred during plant identification: {str(e)}"
            }
