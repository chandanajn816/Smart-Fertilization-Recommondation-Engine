import os
import json
import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report


def train_and_evaluate():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.abspath(os.path.join(base_dir, ".."))
    
    # Dataset path
    data_path = os.path.join(project_dir, "data", "fertilizer_prediction.csv")
    if not os.path.exists(data_path):
        data_path = os.path.join(base_dir, "dataset", "fertilizer_prediction.csv")
    
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Fertilizer dataset not found at {data_path}")

    print(f"Loading dataset from: {data_path}")
    df = pd.read_csv(data_path)

    # Clean column names (strip whitespace)
    df.columns = df.columns.str.strip()

    # Features and target
    target_col = "Fertilizer Name"
    X = df.drop(columns=[target_col])
    y = df[target_col]

    numeric_features = ["Temparature", "Humidity", "Moisture", "Nitrogen", "Potassium", "Phosphorous"]
    categorical_features = ["Soil Type", "Crop Type"]

    print(f"Dataset shape: {df.shape}")
    print(f"Classes ({len(y.unique())}): {list(y.unique())}")

    # Preprocessing pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_features),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features)
        ]
    )

    # Train-test split (80/20, stratified by fertilizer class)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    models = {
        "Decision Tree (Baseline)": DecisionTreeClassifier(random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(random_state=42)
    }

    metrics_summary = {}
    best_model_name = None
    best_f1 = -1.0
    best_pipeline = None

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    for name, clf in models.items():
        pipeline = Pipeline(steps=[
            ("preprocessor", preprocessor),
            ("classifier", clf)
        ])

        # Cross-validation on training data only
        cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="accuracy")
        
        # Fit on training set
        pipeline.fit(X_train, y_train)

        # Evaluate on unseen held-out test set
        y_pred = pipeline.predict(X_test)

        test_acc = float(accuracy_score(y_test, y_pred))
        test_precision = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
        test_recall = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
        test_f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

        report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

        print(f"\n--- {name} ---")
        print(f"Train CV Accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
        print(f"Test Accuracy:     {test_acc:.4f}")
        print(f"Test Precision:    {test_precision:.4f}")
        print(f"Test Recall:       {test_recall:.4f}")
        print(f"Test F1-Score:     {test_f1:.4f}")

        metrics_summary[name] = {
            "cv_accuracy_mean": round(float(cv_scores.mean()), 4),
            "cv_accuracy_std": round(float(cv_scores.std()), 4),
            "test_accuracy": round(test_acc, 4),
            "test_precision": round(test_precision, 4),
            "test_recall": round(test_recall, 4),
            "test_f1_score": round(test_f1, 4),
            "classification_report": report
        }

        if test_f1 > best_f1:
            best_f1 = test_f1
            best_model_name = name
            best_pipeline = pipeline

    print(f"\nSelected Best Model: {best_model_name} (Test F1: {best_f1:.4f})")

    # Save models directory
    models_dir = os.path.join(base_dir, "models")
    os.makedirs(models_dir, exist_ok=True)
    model_output_path = os.path.join(models_dir, "fertilizer_model.joblib")

    # Save model artifact with metadata
    model_payload = {
        "pipeline": best_pipeline,
        "model_name": best_model_name,
        "classes": list(best_pipeline.classes_),
        "numeric_features": numeric_features,
        "categorical_features": categorical_features,
        "crops": list(df["Crop Type"].unique()),
        "soil_types": list(df["Soil Type"].unique()),
        "test_metrics": metrics_summary[best_model_name]
    }

    joblib.dump(model_payload, model_output_path)
    print(f"Saved trained model artifact to: {model_output_path}")

    # Save metrics JSON
    metrics_file = os.path.join(base_dir, "model_metrics.json")
    with open(metrics_file, "w") as f:
        json.dump({
            "selected_model": best_model_name,
            "dataset_rows": len(df),
            "features": numeric_features + categorical_features,
            "target": target_col,
            "models_evaluated": metrics_summary
        }, f, indent=2)
    print(f"Saved evaluation metrics to: {metrics_file}")

    return model_payload, metrics_summary


if __name__ == "__main__":
    train_and_evaluate()
