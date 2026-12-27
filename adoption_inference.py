
"""ERRAND PAW AdoptionSpeed inference for the v1 CatBoost package."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier

try:
    from train_adoption_model import build_features
except ImportError as exc:
    raise ImportError(
        "Place adoption_inference.py beside train_adoption_model.py."
    ) from exc


MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_FILE = MODEL_DIR / "errand_paw_adoption_model.cbm"
METADATA_FILE = MODEL_DIR / "errand_paw_preprocessing.json"

CLASS_MEANINGS = {
    0: "Adopted on the same day",
    1: "Adopted within 1 week",
    2: "Adopted within 1 month",
    3: "Adopted within 3 months",
    4: "Not adopted within the first 3 months",
}


class AdoptionPredictor:

    def __init__(
        self,
        model_path: str | Path = MODEL_FILE,
        metadata_path: str | Path = METADATA_FILE
    ):

        model_path = Path(model_path)
        metadata_path = Path(metadata_path)

        if not model_path.is_file() or not metadata_path.is_file():
            raise FileNotFoundError(
                "Adoption model files are missing. "
                "Expected the model and matching preprocessing JSON in models/."
            )

        self.metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        if self.metadata.get("preprocessing_version") != (
            "errand-paw-adoptionspeed-v1"
        ):
            raise ValueError(
                "Unsupported preprocessing version; refusing mismatched model files."
            )

        self.model = CatBoostClassifier()
        self.model.load_model(str(model_path))

        # Model diagnostics
        self.model_path = str(model_path.resolve())
        self.model_size_mb = round(
            model_path.stat().st_size / (1024 * 1024), 2
        )
        self.model_tree_count = self.model.tree_count_

        self.feature_names = self.metadata["feature_names"]
        self.frequency_maps = self.metadata["frequency_maps"]

    def predict(
        self,
        pet: dict[str, Any] | pd.DataFrame
    ) -> dict[str, Any]:

        frame = (
            pet.copy()
            if isinstance(pet, pd.DataFrame)
            else pd.DataFrame([pet])
        )

        required = self.metadata["base_columns"]

        missing = [
            column for column in required
            if column not in frame.columns
        ]

        if missing:
            raise ValueError(
                f"Missing pet profile fields: {', '.join(missing)}"
            )

        features, _, _ = build_features(
            frame,
            frequency_maps=self.frequency_maps
        )

        features = features.reindex(
            columns=self.feature_names
        )

        probabilities = self.model.predict_proba(features)

        predictions = (
            self.model.predict(features)
            .reshape(-1)
            .astype(int)
        )

        results = []

        for prediction, probs in zip(predictions, probabilities):

            results.append({
                "predicted_class": int(prediction),

                "class_meaning": CLASS_MEANINGS.get(
                    int(prediction),
                    "Unknown"
                ),

                "probabilities": {
                    int(index): float(probability)
                    for index, probability in enumerate(probs)
                },

                "confidence": float(np.max(probs)),
            })

        return (
            results[0]
            if len(results) == 1
            else {"predictions": results}
        )
        
