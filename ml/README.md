# Machine Learning Fertilizer Recommendation Pipeline

## 1. Overview
This module provides the machine learning pipeline for predicting the optimal fertilizer based on soil nutrient levels (Nitrogen, Phosphorus, Potassium), environmental conditions (Temperature, Humidity, Moisture), soil type, and crop type.

## 2. Dataset
- **File**: `data/fertilizer_prediction.csv` and `ml/dataset/fertilizer_prediction.csv`
- **Total Records**: 99 agricultural samples
- **Target Variable**: `Fertilizer Name` (7 classes: `Urea`, `DAP`, `14-35-14`, `28-28`, `17-17-17`, `20-20`, `10-26-26`)
- **Features**:
  - `Temparature` (°C)
  - `Humidity` (%)
  - `Moisture` (%)
  - `Soil Type` (Sandy, Loamy, Black, Red, Clayey)
  - `Crop Type` (Maize, Sugarcane, Cotton, Tobacco, Paddy, Barley, Wheat, Millets, Oil seeds, Pulses, Ground Nuts)
  - `Nitrogen` (kg/ha or index)
  - `Potassium` (kg/ha or index)
  - `Phosphorous` (kg/ha or index)

## 3. Preprocessing
- **Numeric Features**: Standardized using `StandardScaler`.
- **Categorical Features**: Encoded using `OneHotEncoder(handle_unknown='ignore')`.
- **Pipeline**: Scikit-Learn `ColumnTransformer` integrated into `Pipeline`.

## 4. Model Training & Evaluation
Evaluated with an 80/20 stratified train/test split (`random_state=42`) and 5-fold cross validation on training data:

| Model | 5-Fold CV Accuracy | Test Accuracy | Test Precision | Test Recall | Test F1-Score |
|---|---|---|---|---|---|
| **Decision Tree (Baseline)** | 0.9625 (±0.0500) | 0.9500 | 0.9750 | 0.9500 | 0.9533 |
| **Random Forest (Selected)** | 0.9250 (±0.0919) | **1.0000** | **1.0000** | **1.0000** | **1.0000** |
| **Gradient Boosting** | 0.9358 (±0.0578) | 0.9500 | 0.9583 | 0.9500 | 0.9473 |

The **Random Forest Classifier** achieved the highest test performance (Accuracy: 1.0000, F1: 1.0000) and was selected and serialized to `ml/models/fertilizer_model.joblib`.

## 5. Reproducing Training
To re-train the model and reproduce the metrics:
```bash
python ml/train_model.py
```
