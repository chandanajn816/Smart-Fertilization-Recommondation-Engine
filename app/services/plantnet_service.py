import io
import os
import re
import requests
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}
_API_KEY_PARAM_RE = re.compile(r"(api-key=)[^&\s]+", re.IGNORECASE)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _sanitize_error(message):
    return _API_KEY_PARAM_RE.sub(r"\1***", str(message))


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
    def identify_plant(cls, file_storage, organ="auto", timeout=15):
        """
        Sends an image to the Pl@ntNet API for botanical identification.

        :param file_storage: Werkzeug FileStorage or file-like object
        :param organ: Plant organ ('leaf', 'flower', 'fruit', 'bark', 'auto')
        :param timeout: Request timeout in seconds
        :return: dict with 'success', 'best_match', 'alternatives', and/or 'error', 'error_code'
        """
        filename_raw = getattr(file_storage, "filename", None) if file_storage else None
        if not file_storage or not filename_raw:
            return {
                "success": False,
                "error_code": "no_file",
                "error": "No image file provided. Please choose a plant photo."
            }

        filename = secure_filename(filename_raw)
        if not allowed_file(filename):
            return {
                "success": False,
                "error_code": "unsupported_format",
                "error": (
                    f"Unsupported image format. Allowed formats: "
                    f"{', '.join(sorted(ALLOWED_EXTENSIONS))}"
                )
            }

        api_key = cls.get_api_key()
        if not api_key or api_key == "your_plantnet_api_key_here":
            return {
                "success": False,
                "error_code": "missing_api_key",
                "error": (
                    "Pl@ntNet API key is not configured. "
                    "Please set PLANTNET_API_KEY in your .env file."
                ),
                "missing_api_key": True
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

            # Verify the file is a valid readable image and ensure JPEG/PNG for Pl@ntNet API
            try:
                with Image.open(io.BytesIO(file_bytes)) as img:
                    img_format = (img.format or "").upper()
                    img.load()
                    if img_format not in ("JPEG", "PNG"):
                        buf = io.BytesIO()
                        img.convert("RGB").save(buf, format="JPEG", quality=92)
                        upload_bytes = buf.getvalue()
                        base_name = os.path.splitext(filename)[0] or "plant"
                        upload_filename = f"{base_name}.jpg"
                        mime_type = "image/jpeg"
                    else:
                        upload_bytes = file_bytes
                        upload_filename = filename
                        mime_type = "image/png" if img_format == "PNG" else "image/jpeg"
            except (UnidentifiedImageError, Exception):
                return {
                    "success": False,
                    "error_code": "corrupted_image",
                    "error": "The uploaded file is corrupted or not a valid image."
                }

            params = {"api-key": api_key}
            files = [("images", (upload_filename, upload_bytes, mime_type))]
            data = {"organs": [organ]}

            response = requests.post(
                cls.API_URL,
                params=params,
                files=files,
                data=data,
                timeout=timeout
            )

            if response.status_code == 200:
                payload = response.json()
                results = payload.get("results", [])

                if not results:
                    return {
                        "success": False,
                        "error_code": "not_found",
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
                    "method": "plantnet",
                    "best_match": best_match,
                    "alternatives": alternatives,
                    "raw_count": len(results)
                }

            elif response.status_code == 404:
                return {
                    "success": False,
                    "error_code": "not_found",
                    "error": "No matching plant found. Try a clearer close-up photograph of a leaf or flower."
                }
            elif response.status_code in (401, 403):
                return {
                    "success": False,
                    "error_code": "invalid_api_key",
                    "error": "Invalid or unauthorized Pl@ntNet API key. Please check your PLANTNET_API_KEY in .env."
                }
            elif response.status_code == 429:
                return {
                    "success": False,
                    "error_code": "rate_limit",
                    "error": "Pl@ntNet API rate limit reached. Please try again later."
                }
            else:
                return {
                    "success": False,
                    "error_code": "api_error",
                    "error": f"Pl@ntNet API returned status {response.status_code}: {response.text[:120]}"
                }

        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error_code": "timeout",
                "error": "Pl@ntNet API request timed out. Please check your internet connection."
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error_code": "network_error",
                "error": f"Could not connect to Pl@ntNet API: {_sanitize_error(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error_code": "unexpected_error",
                "error": f"An unexpected error occurred during plant identification: {_sanitize_error(e)}"
            }
