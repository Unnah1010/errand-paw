"""
ERRAND PAW - Animal Adoption Prediction Engine

Trains a machine-learning model using the PetFinder adoption dataset.
Target: AdoptionSpeed (classes 0 to 4).
"""

from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


MODEL_DIR = Path("models")
MODEL_PATH = MODEL_DIR / "adoption_model.joblib"

TARGET = "AdoptionSpeed"

# Columns that should not be used as predictive features.
DROP_COLUMNS = [
    "PetID",
    "RescuerID",
    "Description",
    "Name",
    "AdoptionSpeed"
]


def load_dataset(file_path):
    """Load the animal adoption dataset."""

    data = pd.read_csv(file_path)

    if TARGET not in data.columns:
        raise ValueError(
            f"Dataset must contain a '{TARGET}' column."
        )

    return data


def prepare_features(data):
    """Prepare numerical and categorical features."""

    data = data.copy()

    y = pd.to_numeric(
        data[TARGET], errors="coerce"
    )

    valid_rows = y.notna()
    data = data.loc[valid_rows].copy()
    y = y.loc[valid_rows].astype(int)

    if not y.between(0, 4).all():
        raise ValueError(
            "AdoptionSpeed must contain values from 0 to 4."
        )

    X = data.drop(
        columns=[
            col for col in DROP_COLUMNS
            if col in data.columns
        ],
        errors="ignore"
    )

    if X.empty:
        raise ValueError("No usable prediction features found.")

    numerical_columns = X.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = X.select_dtypes(
        exclude=["number"]
    ).columns.tolist()

    transformers = []

    if numerical_columns:
        numerical_pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler())
        ])

        transformers.append((
            "numerical",
            numerical_pipeline,
            numerical_columns
        ))

    if categorical_columns:
        categorical_pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore"))
        ])

        transformers.append((
            "categorical",
            categorical_pipeline,
            categorical_columns
        ))

    preprocessor = ColumnTransformer(transformers)

    return X, y, preprocessor


def train_adoption_model(file_path):
    """Train and evaluate the adoption prediction model."""

    data = load_dataset(file_path)

    X, y, preprocessor = prepare_features(data)

    if len(X) < 10:
        raise ValueError(
            "At least 10 valid records are required for training."
        )

    stratify = (
        y if y.value_counts().min() >= 2 else None
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=stratify
    )

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=42
        ))
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    metrics = {
        "accuracy": accuracy_score(y_test, predictions),
        "weighted_f1": f1_score(
            y_test,
            predictions,
            average="weighted",
            zero_division=0
        )
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    return model, metrics


def load_trained_model():
    """Load a previously trained adoption model."""

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "No trained model found. Train the model first."
        )

    return joblib.load(MODEL_PATH)


def predict_adoption(model, animal_data):
    """
    Predict adoption speed and estimated adoption likelihood.

    animal_data should be a dictionary or a pandas DataFrame
    containing the same input features used during training.
    """

    if isinstance(animal_data, dict):
        animal_data = pd.DataFrame([animal_data])

    predicted_speed = int(model.predict(animal_data)[0])

    probabilities = model.predict_proba(animal_data)[0]
    classes = model.named_steps["classifier"].classes_

    # AdoptionSpeed 4 represents the slowest outcome.
    not_adopted_probability = sum(
        probability
        for label, probability in zip(classes, probabilities)
        if label == 4
    )

    adoption_likelihood = (
        1 - not_adopted_probability
    ) * 100

    return {
        "predicted_adoption_speed": predicted_speed,
        "estimated_adoption_likelihood": round(
            adoption_likelihood, 2
        )
    }


if __name__ == "__main__":
    print("ERRAND PAW Adoption Prediction Engine")
    print("Place your training CSV at data/train.csv")

    dataset_path = Path("data/train.csv")

    if dataset_path.exists():
        trained_model, results = train_adoption_model(
            dataset_path
        )

        print("Model training completed.")
        print(f"Accuracy: {results['accuracy']:.4f}")
        print(f"Weighted F1: {results['weighted_f1']:.4f}")
    else:
        print("Training dataset not found.")
        print("No model has been trained yet.")
  
