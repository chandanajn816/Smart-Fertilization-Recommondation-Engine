# -*- coding: utf-8 -*-
import io
import os
import pytest
import requests
from PIL import Image

from app import create_app, db
from app.models import Field, PlantIdentification
from app.plant_translations import translate_plant_name
from app.services.hybrid_plant_service import HybridPlantIdentificationService
from app.services.local_plant_model_service import LocalPlantModelService
from app.services.plantnet_service import PlantNetService
from app.services.prediction_service import PredictionService


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "test-secret-key",
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _create_user_and_login(client, email="multi@farmer.com", name="Farmer Test"):
    client.post("/auth/signup", data={
        "name": name,
        "email": email,
        "password": "password123",
    })
    client.post("/auth/login", data={
        "email": email,
        "password": "password123",
    })


def _make_jpeg_bytes(color=(34, 139, 34), size=(224, 224)):
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="JPEG")
    buf.seek(0)
    return buf


# ============================================================
# 1. FOUR-LANGUAGE SUPPORT ACROSS ALL PAGES & LOGIN PERSISTENCE
# ============================================================
@pytest.mark.parametrize("lang,login_marker,dash_marker,plant_marker", [
    ("en", "Login", "My Agricultural Fields", "Plant Identification"),
    ("kn", "ಲಾಗಿನ್", "ನನ್ನ ಕೃಷಿ ಹೊಲಗಳು", "ಸಸ್ಯ ಗುರುತಿಸುವಿಕೆ"),
    ("te", "లాగిన్", "నా వ్యవసాయ పొలాలు", "మొక్క గుర్తింపు"),
    ("hi", "लॉगिन", "मेरे कृषि खेत", "पौधे की पहचान"),
])
def test_four_languages_across_all_pages(client, lang, login_marker, dash_marker, plant_marker):
    # Switch language before login
    client.get(f"/set-language/{lang}")

    # Login & Signup pages
    login_resp = client.get("/auth/login")
    assert login_resp.status_code == 200
    assert login_marker in login_resp.get_data(as_text=True)

    signup_resp = client.get("/auth/signup")
    assert signup_resp.status_code == 200

    # Register & Login (language must persist across login!)
    _create_user_and_login(client, email=f"{lang}@test.com")
    dash_resp = client.get("/dashboard")
    assert dash_resp.status_code == 200
    assert dash_marker in dash_resp.get_data(as_text=True)

    # Create a field with coordinates
    client.post("/fields/add", data={
        "name": "Plot One",
        "location": "Mandya, Karnataka, India",
        "area": "2.5",
        "crop_type": "Tomato",
        "latitude": "12.5218",
        "longitude": "76.8951",
    })

    # Visit all authenticated pages and verify HTTP 200 + UTF-8 localized text
    pages = [
        ("/auth/profile", plant_marker),
        ("/fields/add", dash_marker[:2] if lang == "en" else ""),
        ("/fields/1", plant_marker[:3]),
        ("/fields/1/soil", ""),
        ("/fields/1/identify", plant_marker[:3]),
        ("/fields/1/map", ""),
        ("/fields/crop", ""),
        ("/plant-identification/", plant_marker),
    ]
    for url, expected_sub in pages:
        r = client.get(url)
        assert r.status_code == 200, f"Failed {url} in lang={lang}"
        if expected_sub:
            assert expected_sub in r.get_data(as_text=True)

    # Generate a soil analysis & check recommendation page in selected language
    rec_resp = client.post("/fields/1/soil", data={
        "nitrogen": "37",
        "phosphorus": "0",
        "potassium": "0",
        "ph": "6.5",
        "temperature": "26",
        "humidity": "52",
        "moisture": "38",
        "soil_type": "Sandy",
        "crop_type": "Maize",
    }, follow_redirects=True)
    assert rec_resp.status_code == 200
    assert "Urea" in rec_resp.get_data(as_text=True)


# ============================================================
# 2. MULTILINGUAL PLANT, FRUIT & VEGETABLE TRANSLATIONS
# ============================================================
def test_multilingual_plant_names():
    assert translate_plant_name("Tomato", "kn") == "ಟೊಮೇಟೊ"
    assert translate_plant_name("Tomato", "te") == "టమాటా"
    assert translate_plant_name("Tomato", "hi") == "टमाटर"

    assert translate_plant_name("Mango", "kn") == "ಮಾವು"
    assert translate_plant_name("Mango", "te") == "మామిడి"
    assert translate_plant_name("Mango", "hi") == "आम"

    assert translate_plant_name("Banana", "kn") == "ಬಾಳೆಹಣ್ಣು"
    assert translate_plant_name("Banana", "te") == "అరటిపండు"
    assert translate_plant_name("Banana", "hi") == "केला"


# ============================================================
# 3. HYBRID PLANT IDENTIFICATION (PLANTNET + LOCAL FALLBACK)
# ============================================================
def test_hybrid_uses_plantnet_when_api_succeeds(monkeypatch):
    monkeypatch.setenv("PLANTNET_API_KEY", "valid-test-key")

    class FakeResp:
        status_code = 200
        def json(self):
            return {
                "results": [
                    {
                        "score": 0.91,
                        "species": {
                            "scientificNameWithoutAuthor": "Solanum lycopersicum",
                            "scientificName": "Solanum lycopersicum L.",
                            "commonNames": ["Tomato", "Garden tomato"],
                            "family": {"scientificNameWithoutAuthor": "Solanaceae"},
                            "genus": {"scientificNameWithoutAuthor": "Solanum"},
                        },
                    },
                    {
                        "score": 0.05,
                        "species": {
                            "scientificNameWithoutAuthor": "Capsicum annuum",
                            "scientificName": "Capsicum annuum L.",
                            "commonNames": ["Bell Pepper"],
                            "family": {"scientificNameWithoutAuthor": "Solanaceae"},
                            "genus": {"scientificNameWithoutAuthor": "Capsicum"},
                        },
                    },
                ]
            }

    monkeypatch.setattr(requests, "post", lambda *a, **kw: FakeResp())

    img = _make_jpeg_bytes()
    img.filename = "tomato.jpg"
    res = HybridPlantIdentificationService.identify(img, organ="fruit", lang="kn")

    assert res["success"] is True
    assert res["method"] == "plantnet"
    assert res["fallback_used"] is False
    assert res["best_match"]["common_name"] == "Tomato"
    assert res["best_match"]["localized_name"] == "ಟೊಮೇಟೊ"
    assert res["best_match"]["scientific_name"] == "Solanum lycopersicum"
    assert len(res["alternatives"]) == 1


@pytest.mark.parametrize("failure_mode", ["missing_key", "invalid_key", "timeout", "network_error"])
def test_hybrid_falls_back_to_local_model_offline(monkeypatch, failure_mode):
    if failure_mode == "missing_key":
        monkeypatch.setenv("PLANTNET_API_KEY", "")
    elif failure_mode == "invalid_key":
        monkeypatch.setenv("PLANTNET_API_KEY", "bad-key")
        class Fake401:
            status_code = 401
            text = "Unauthorized"
        monkeypatch.setattr(requests, "post", lambda *a, **kw: Fake401())
    elif failure_mode == "timeout":
        monkeypatch.setenv("PLANTNET_API_KEY", "test-key")
        def raise_timeout(*a, **kw):
            raise requests.exceptions.Timeout("Read timed out")
        monkeypatch.setattr(requests, "post", raise_timeout)
    elif failure_mode == "network_error":
        monkeypatch.setenv("PLANTNET_API_KEY", "test-key")
        def raise_conn(*a, **kw):
            raise requests.exceptions.ConnectionError("Offline")
        monkeypatch.setattr(requests, "post", raise_conn)

    assert LocalPlantModelService.is_available(), "Local MobileNetV2 model must be trained and saved first"

    img = _make_jpeg_bytes()
    img.filename = "sample.jpg"
    res = HybridPlantIdentificationService.identify(img, organ="auto", lang="te")

    assert res["success"] is True
    assert res["method"] == "local_model"
    assert res["fallback_used"] is True
    assert res["best_match"]["common_name"]
    assert res["best_match"]["localized_name"]
    assert res["best_match"]["scientific_name"]
    assert res["best_match"]["category"]
    assert len(res["top_predictions"]) >= 3


def test_real_dataset_samples_offline_classification(monkeypatch):
    """Verify local MobileNetV2 classifies real plant, fruit, and vegetable images offline."""
    monkeypatch.setenv("PLANTNET_API_KEY", "")
    def fail_if_called(*a, **kw):
        raise AssertionError("Network should not be called when API key is missing")
    monkeypatch.setattr(requests, "post", fail_if_called)

    dataset_dir = os.path.join("ml", "plant_dataset")
    if not os.path.isdir(dataset_dir):
        pytest.skip("ml/plant_dataset not present")

    for cls_name in ["Tomato", "Mango", "Sugarcane"]:
        cls_dir = os.path.join(dataset_dir, cls_name)
        if not os.path.isdir(cls_dir):
            continue
        files = [f for f in os.listdir(cls_dir) if f.lower().endswith(".jpg")]
        if not files:
            continue
        sample_path = os.path.join(cls_dir, files[0])
        with open(sample_path, "rb") as f:
            buf = io.BytesIO(f.read())
        buf.filename = f"{cls_name}.jpg"
        res = HybridPlantIdentificationService.identify(buf, lang="hi")
        assert res["success"] is True
        assert res["method"] == "local_model"
        top3_names = [p["common_name"] for p in res["top_predictions"][:3]]
        assert cls_name in top3_names, f"Expected {cls_name} in top 3, got {top3_names}"


# ============================================================
# 4. UNSUPPORTED AND CORRUPTED IMAGES + ROUTE INTEGRATION
# ============================================================
def test_unsupported_and_corrupted_images_handled_gracefully(client, monkeypatch):
    monkeypatch.setenv("PLANTNET_API_KEY", "")
    _create_user_and_login(client, email="imgcheck@test.com")
    client.post("/fields/add", data={
        "name": "Test Farm",
        "location": "Karnataka",
        "area": "1.0",
        "crop_type": "Tomato",
    })

    # Unsupported extension on standalone route
    resp_unsup = client.post("/plant-identification/", data={
        "plant_image": (io.BytesIO(b"hello"), "malware.exe"),
    }, content_type="multipart/form-data")
    assert resp_unsup.status_code == 200
    assert "Unsupported image format" in resp_unsup.get_data(as_text=True)

    # Corrupted image bytes on standalone route
    resp_corrupt = client.post("/plant-identification/", data={
        "plant_image": (io.BytesIO(b"not-valid-jpeg-bytes"), "broken.jpg"),
    }, content_type="multipart/form-data")
    assert resp_corrupt.status_code == 200
    assert "corrupted" in resp_corrupt.get_data(as_text=True).lower()

    # Valid offline identification on field route saves PlantIdentification record
    valid_img = _make_jpeg_bytes()
    resp_field = client.post("/fields/1/identify", data={
        "image": (valid_img, "leaf.jpg"),
        "organ": "leaf",
    }, content_type="multipart/form-data", follow_redirects=True)
    assert resp_field.status_code == 200
    assert "Identification Result" in resp_field.get_data(as_text=True)
    assert "Local Trained AI Model" in resp_field.get_data(as_text=True)

    with client.application.app_context():
        rec = PlantIdentification.query.filter_by(field_id=1).first()
        assert rec is not None


def test_fertilizer_prediction_preserves_behavior_across_languages():
    for lang in ("en", "kn", "te", "hi"):
        res = PredictionService.predict_fertilizer(
            nitrogen=37, phosphorus=0, potassium=0,
            temperature=26, humidity=52, moisture=38,
            soil_type="Sandy", crop_type="Maize", ph=6.5, lang=lang
        )
        assert res["success"] is True
        assert res["predicted_fertilizer"] == "Urea"
        assert res["fertilizer_info"]["npk_ratio"] == "46-0-0"
