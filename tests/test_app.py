import io
import pytest
from app import create_app, db
from app.models import User, Field, SoilAnalysis
from app.services.plantnet_service import PlantNetService
from app.services.prediction_service import PredictionService


@pytest.fixture
def app(monkeypatch):
    # Use in-memory SQLite for testing BEFORE create_app() initializes SQLAlchemy
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "test-secret-key"
    })

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


# ============================================================
# PHASE 1: FOUNDATION & STARTUP TESTS
# ============================================================
def test_app_startup(client):
    """Test that the application starts and root redirects to login or dashboard."""
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_login_page_renders(client):
    """Test that the login page renders with HTTP 200 and expected HTML."""
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert b"Login" in response.data
    assert b"Email Address" in response.data


# ============================================================
# PHASE 2: AUTHENTICATION TESTS
# ============================================================
def test_registration_success(client, app):
    """Test standard user registration flow."""
    response = client.post("/auth/signup", data={
        "name": "Farmer John",
        "email": "john@example.com",
        "password": "secretpassword123"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Account created successfully" in response.data

    with app.app_context():
        user = User.query.filter_by(email="john@example.com").first()
        assert user is not None
        assert user.name == "Farmer John"
        # Password should be hashed, never plain text
        assert user.password != "secretpassword123"
        assert user.password.startswith("$2")


def test_registration_duplicate_email(client):
    """Test that duplicate email registration is rejected."""
    client.post("/auth/signup", data={
        "name": "User One",
        "email": "duplicate@example.com",
        "password": "password123"
    })

    response = client.post("/auth/signup", data={
        "name": "User Two",
        "email": "duplicate@example.com",
        "password": "password456"
    }, follow_redirects=True)

    assert b"Email is already registered" in response.data


def test_registration_missing_fields(client):
    """Test registration validation with missing fields."""
    response = client.post("/auth/signup", data={
        "name": "",
        "email": "invalid@example.com",
        "password": "password123"
    }, follow_redirects=True)
    assert b"All fields (Name, Email, Password) are required" in response.data


def test_registration_short_password(client):
    """Test password length validation."""
    response = client.post("/auth/signup", data={
        "name": "Short Pass",
        "email": "short@example.com",
        "password": "123"
    }, follow_redirects=True)
    assert b"Password must be at least 6 characters long" in response.data


def test_login_and_logout(client):
    """Test valid login and logout flows."""
    # Register
    client.post("/auth/signup", data={
        "name": "Test User",
        "email": "testuser@example.com",
        "password": "correctpassword"
    })

    # Incorrect login
    bad_login = client.post("/auth/login", data={
        "email": "testuser@example.com",
        "password": "wrongpassword"
    }, follow_redirects=True)
    assert b"Invalid email or password" in bad_login.data

    # Valid login
    good_login = client.post("/auth/login", data={
        "email": "testuser@example.com",
        "password": "correctpassword"
    }, follow_redirects=True)
    assert good_login.status_code == 200
    assert b"My Agricultural Fields" in good_login.data

    # Logout
    logout_resp = client.get("/auth/logout", follow_redirects=True)
    assert b"You have been successfully logged out" in logout_resp.data


def test_protected_routes_unauthenticated(client):
    """Test that protected pages redirect unauthenticated users to login."""
    endpoints = ["/dashboard", "/fields/add", "/fields/1"]
    for ep in endpoints:
        resp = client.get(ep, follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]


# ============================================================
# PHASE 3: FIELD MANAGEMENT TESTS
# ============================================================
def login_helper(client, email="farmer@field.com", name="Farmer Sam"):
    client.post("/auth/signup", data={
        "name": name,
        "email": email,
        "password": "password123"
    })
    client.post("/auth/login", data={
        "email": email,
        "password": "password123"
    })


def test_create_field_validation(client):
    """Test field creation with missing and valid fields."""
    login_helper(client)

    # Missing name
    resp = client.post("/fields/add", data={
        "name": "",
        "location": "North Zone",
        "area": "2.5",
        "crop_type": "Maize"
    }, follow_redirects=True)
    assert b"Field name is required" in resp.data

    # Invalid area
    resp = client.post("/fields/add", data={
        "name": "Green Valley",
        "location": "North Zone",
        "area": "-5",
        "crop_type": "Maize"
    }, follow_redirects=True)
    assert b"Field area must be greater than 0" in resp.data

    # Valid creation
    resp = client.post("/fields/add", data={
        "name": "Green Valley",
        "location": "North Zone",
        "area": "4.5",
        "crop_type": "Maize"
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Green Valley" in resp.data
    assert b"4.5 acres" in resp.data


def test_field_isolation_between_users(client, app):
    """Test that User B cannot access User A's fields."""
    # User A creates field
    login_helper(client, email="userA@test.com", name="User A")
    client.post("/fields/add", data={
        "name": "User A Private Field",
        "location": "Sector 1",
        "area": "10",
        "crop_type": "Cotton"
    })

    with app.app_context():
        field_a = Field.query.filter_by(name="User A Private Field").first()
        field_a_id = field_a.id

    # Logout User A
    client.get("/auth/logout")

    # User B logs in
    login_helper(client, email="userB@test.com", name="User B")

    # User B attempts to view User A's field
    resp = client.get(f"/fields/{field_a_id}", follow_redirects=True)
    assert b"You do not have permission to view this field" in resp.data

    # User B's dashboard should not show User A's field
    dash = client.get("/dashboard")
    assert b"User A Private Field" not in dash.data


# ============================================================
# PHASE 4: PLANT IDENTIFICATION TESTS (PL@NTNET)
# ============================================================
def test_plantnet_service_missing_api_key(monkeypatch):
    """Test that PlantNet service handles missing API key gracefully."""
    monkeypatch.setenv("PLANTNET_API_KEY", "")
    dummy_file = io.BytesIO(b"fake image bytes")
    dummy_file.filename = "leaf.jpg"
    dummy_file.mimetype = "image/jpeg"

    result = PlantNetService.identify_plant(dummy_file)
    assert result["success"] is False
    assert "Pl@ntNet API key is not configured" in result["error"]


def test_plantnet_service_invalid_file_format():
    """Test that unsupported file formats are rejected."""
    bad_file = io.BytesIO(b"not an image")
    bad_file.filename = "script.py"
    bad_file.mimetype = "text/x-python"

    result = PlantNetService.identify_plant(bad_file)
    assert result["success"] is False
    assert "Unsupported image format" in result["error"]


def test_identify_crop_route_missing_key_behavior(client):
    """Test identify crop page renders gracefully even when API key is unconfigured."""
    login_helper(client, email="plant@test.com")
    client.post("/fields/add", data={
        "name": "Botanical Plot",
        "location": "Greenhouse 1",
        "area": "1.0",
        "crop_type": "Unknown"
    })
    resp = client.get("/fields/1/identify")
    assert resp.status_code == 200
    assert b"Crop & Plant Identification" in resp.data


# ============================================================
# PHASE 5: SOIL DATA COLLECTION & VALIDATION TESTS
# ============================================================
def test_soil_data_validation_ranges(client):
    """Test that soil data validation rejects values outside agricultural ranges."""
    login_helper(client, email="soil@test.com")
    client.post("/fields/add", data={
        "name": "Soil Test Field",
        "location": "Zone 4",
        "area": "3.0",
        "crop_type": "Wheat"
    })

    # Out of range Nitrogen (> 300)
    resp = client.post("/fields/1/soil", data={
        "nitrogen": "450",
        "phosphorus": "20",
        "potassium": "20",
        "ph": "6.5",
        "temperature": "25",
        "humidity": "60",
        "moisture": "40",
        "soil_type": "Loamy",
        "crop_type": "Wheat"
    }, follow_redirects=True)
    assert b"Nitrogen (N) must be between 0 and 300 kg/ha" in resp.data

    # Out of range pH (< 3.0)
    resp = client.post("/fields/1/soil", data={
        "nitrogen": "30",
        "phosphorus": "20",
        "potassium": "20",
        "ph": "1.5",
        "temperature": "25",
        "humidity": "60",
        "moisture": "40",
        "soil_type": "Loamy",
        "crop_type": "Wheat"
    }, follow_redirects=True)
    assert b"Soil pH must be between 3.0 and 11.0" in resp.data


# ============================================================
# PHASE 6: MACHINE LEARNING FERTILIZER PREDICTION TESTS
# ============================================================
def test_ml_prediction_service():
    """Test that ML PredictionService returns accurate fertilizer recommendations."""
    res = PredictionService.predict_fertilizer(
        nitrogen=37, phosphorus=0, potassium=0,
        temperature=26, humidity=52, moisture=38,
        soil_type="Sandy", crop_type="Maize", ph=6.5
    )
    assert res["success"] is True
    assert res["predicted_fertilizer"] == "Urea"
    assert res["confidence"] > 0.5
    assert "npk_ratio" in res["fertilizer_info"]
    assert "status" in res["ph_analysis"]


def test_complete_end_to_end_flow(client, app):
    """
    Test complete lifecycle from Phase 1 through Phase 6:
    REGISTER -> LOGIN -> DASHBOARD -> CREATE FIELD -> IDENTIFY CROP -> ENTER SOIL DATA -> ML PREDICTION -> RECOMMENDATION
    """
    # 1. Register
    reg_resp = client.post("/auth/signup", data={
        "name": "End2End Farmer",
        "email": "e2e@farmer.com",
        "password": "strongpassword123"
    }, follow_redirects=True)
    assert b"Account created successfully" in reg_resp.data

    # 2. Login
    login_resp = client.post("/auth/login", data={
        "email": "e2e@farmer.com",
        "password": "strongpassword123"
    }, follow_redirects=True)
    assert b"Welcome back, End2End Farmer" in login_resp.data

    # 3. Create Field
    field_resp = client.post("/fields/add", data={
        "name": "Riverbend Plot",
        "location": "Cauvery Basin",
        "area": "5.0",
        "crop_type": "Paddy"
    }, follow_redirects=True)
    assert b"Riverbend Plot" in field_resp.data

    # 4. Update Crop (simulating identification result selection)
    update_crop_resp = client.post("/fields/1/update_crop", data={
        "crop_type": "Rice"
    }, follow_redirects=True)
    assert b"crop updated to" in update_crop_resp.data
    assert b"Rice" in update_crop_resp.data

    # 5. Enter Soil Data & Run ML Prediction
    soil_resp = client.post("/fields/1/soil", data={
        "nitrogen": "35.0",
        "phosphorus": "0.0",
        "potassium": "0.0",
        "ph": "6.8",
        "temperature": "28.0",
        "humidity": "54.0",
        "moisture": "46.0",
        "soil_type": "Clayey",
        "crop_type": "Paddy"
    }, follow_redirects=True)

    assert soil_resp.status_code == 200
    assert b"Fertilizer Recommendation Report" in soil_resp.data
    assert b"AI RECOMMENDED FERTILIZER" in soil_resp.data
    assert b"Urea" in soil_resp.data
    assert b"46-0-0" in soil_resp.data

    # 6. Verify in Database
    with app.app_context():
        analysis = SoilAnalysis.query.filter_by(field_id=1).first()
        assert analysis is not None
        assert analysis.recommended_fertilizer == "Urea"
        assert analysis.ph == 6.8
        assert analysis.nitrogen == 35.0
