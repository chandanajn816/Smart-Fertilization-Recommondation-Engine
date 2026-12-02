# Smart Fertilizer Recommendation Engine

A full-stack Flask web application for agricultural field management, **4-language localization (English, Kannada, Telugu, Hindi)**, **Hybrid Plant Identification (Pl@ntNet API + Offline MobileNetV2 AI)**, and **Machine Learning Fertilizer Recommendations**.

---

## Key Features

### 1. Four-Language Support (UTF-8)
- **Supported Languages:**
  - `en` — English (default)
  - `kn` — ಕನ್ನಡ (Kannada)
  - `te` — తెలుగు (Telugu)
  - `hi` — हिन्दी (Hindi)
- Navbar language selector updates all pages, headings, forms, buttons, flash/error messages, soil/pH advisories, fertilizer reports, profile, and plant identification results.
- Language preference persists in the user session across navigation, login, and logout.
- Regional Noto Sans fonts (`Noto Sans`, `Noto Sans Kannada`, `Noto Sans Telugu`, `Noto Sans Devanagari`) with local system fallbacks.

### 2. Hybrid Plant Identification (Online + Offline Fallback)
Available both per-field (`/fields/<field_id>/identify`) and standalone (`/plant-identification/`):
1. **Tries Pl@ntNet API first** (`app/services/plantnet_service.py`) using `PLANTNET_API_KEY` from `.env`.
2. **Automatic Offline Fallback**: If the API key is missing/invalid, rate-limited, timed out, or offline, the system automatically switches to the locally trained **MobileNetV2** model (`app/services/local_plant_model_service.py`) with zero internet required.
3. **Multilingual Plant Names**: Translates predicted plant, fruit, and vegetable common names into English, Kannada, Telugu, and Hindi while preserving **scientific names unchanged** (`app/plant_translations.py`).
4. Displays predicted name, category (`Agricultural Crop`, `Fruit`, `Vegetable`), confidence %, top predictions, identification method (`Pl@ntNet API` or `Local Trained AI Model`), and low-confidence warnings.

### 3. Machine Learning Fertilizer Recommendation
- Preserves existing user authentication, field management, GPS/location capture, farm satellite map, soil NPK + microclimate input validation, and SQLite database (`instance/fertilizer.db`).
- Uses `RandomForestClassifier` (`ml/models/fertilizer_model.joblib`) trained on `data/fertilizer_prediction.csv` to recommend optimal fertilizer (`Urea`, `DAP`, `14-35-14`, `28-28`, `17-17-17`, `20-20`, `10-26-26`) with probability breakdown and soil pH advisory.

---

## Installation & Setup

### 1. Clone / Open Project Folder
```bash
cd "c:\projects\smart fertilizer recommandation engine"
```

### 2. Create / Activate Virtual Environment & Install Dependencies
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configure `.env`
Copy `.env.example` to `.env` and fill in your values:
```ini
SECRET_KEY=your_secret_key_here
FLASK_ENV=development
DATABASE_URL=sqlite:///fertilizer.db
PLANTNET_API_KEY=your_plantnet_api_key_here
```
> **Offline Usage:** Even if `PLANTNET_API_KEY` is omitted or the machine has no internet connection, plant identification automatically runs offline using `ml/models/plant_classifier.pth` and `ml/models/plant_class_mappings.json`.

### 4. Run the Application
```powershell
.\venv\Scripts\python.exe run.py
```
Open `http://127.0.0.1:5000` in your browser.

---

## Dataset Sources & Retraining Instructions

### Plant Identification Model (MobileNetV2 Transfer Learning)
- **Script:** `ml/train_plant_model.py`
- **Artifacts:**
  - `ml/models/plant_classifier.pth`
  - `ml/models/plant_class_mappings.json`
  - `ml/plant_model_metrics.json`
- **Dataset Sources** (documented in `ml/PLANT_DATASET_SOURCES.md`):
  - `SunnyAgarwal4274/Food_and_Vegetables`
  - `leoho36/plant_village_dataset`
  - `bf369/BeejX-Crop-Disease-Dataset`
  - `Ashmita2000/Cotton_Leaves`
- **Coverage:** 35 classes across Agricultural Crops (8), Fruits (12), and Vegetables (15), totaling 1,742 unique verified images (1,393 train / 349 held-out test).
- **Observed Held-Out Test Evaluation (`ml/plant_model_metrics.json`):**
  - **Accuracy:** `92.26%` (`0.9226`)
  - **Weighted Precision:** `92.75%` (`0.9275`)
  - **Weighted Recall:** `92.26%` (`0.9226`)
  - **Weighted F1-Score:** `92.19%` (`0.9219`)
  - **Macro F1-Score:** `91.41%` (`0.9141`)

To retrain the plant classifier:
```powershell
.\venv\Scripts\python.exe ml\train_plant_model.py
```

### Fertilizer Recommendation Model (Random Forest)
- **Script:** `ml/train_model.py`
- **Dataset:** `data/fertilizer_prediction.csv` (99 records, 7 fertilizer classes)
- **Artifacts:** `ml/models/fertilizer_model.joblib`, `ml/model_metrics.json`
- **Observed Held-Out Test Evaluation (`ml/model_metrics.json`):**
  - **Selected Model:** Random Forest (`Test Accuracy: 1.0000`, `Test F1: 1.0000`, `5-Fold CV Accuracy: 0.9250`)

To retrain the fertilizer classifier:
```powershell
.\venv\Scripts\python.exe ml\train_model.py
```

---

## Running Automated Tests
```powershell
.\venv\Scripts\python.exe -m pytest tests -v
```
