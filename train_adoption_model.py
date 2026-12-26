"""
ERRAND PAW — reproducible AdoptionSpeed training pipeline.

Input:
  train_model_ready.csv (must contain the raw/base PetFinder columns and AdoptionSpeed)

Outputs:
  errand_paw_adoption_model.cbm
  errand_paw_preprocessing.json
  validation_report.json

This is a NEW model. It does not reproduce the undocumented Stage 1C pipeline.
"""
import argparse, json, math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score, classification_report
from catboost import CatBoostClassifier

TARGET = "AdoptionSpeed"
BASE_COLUMNS = [
    "Type", "Name", "Age", "Breed1", "Breed2", "Gender",
    "Color1", "Color2", "Color3", "MaturitySize", "FurLength",
    "Vaccinated", "Dewormed", "Sterilized", "Health", "Quantity",
    "Fee", "State", "RescuerID", "VideoAmt", "Description",
    "PhotoAmt"
]
CAT_BASE = [
    "Type", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3",
    "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized",
    "Health", "State", "RescuerID", "BreedPair", "Type_Gender", "State_Type"
]

def safe_text(s):
    return s.fillna("").astype(str)

def build_features(frame, frequency_maps=None, fit_frequencies=False):
    """Build deterministic features. Frequency maps are learned on training data only."""
    x = frame.reindex(columns=BASE_COLUMNS).copy()
    for c in ["Name", "Description", "RescuerID"]:
        x[c] = safe_text(x[c])

    numeric = [
        "Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2",
        "Color3", "MaturitySize", "FurLength", "Vaccinated", "Dewormed",
        "Sterilized", "Health", "Quantity", "Fee", "State", "VideoAmt", "PhotoAmt"
    ]
    for c in numeric:
        x[c] = pd.to_numeric(x[c], errors="coerce").fillna(-1)

    # Keep categorical source codes categorical for CatBoost.
    for c in ["Type", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health", "State"]:
        x[c] = x[c].round().astype(int).astype(str)
    x["RescuerID"] = safe_text(x["RescuerID"])

    age = pd.to_numeric(x["Age"], errors="coerce").fillna(0).clip(lower=0)
    fee = pd.to_numeric(x["Fee"], errors="coerce").fillna(0).clip(lower=0)
    qty = pd.to_numeric(x["Quantity"], errors="coerce").fillna(1).clip(lower=1)
    photos = pd.to_numeric(x["PhotoAmt"], errors="coerce").fillna(0).clip(lower=0)
    videos = pd.to_numeric(x["VideoAmt"], errors="coerce").fillna(0).clip(lower=0)

    name = safe_text(frame.get("Name", pd.Series("", index=frame.index)))
    desc = safe_text(frame.get("Description", pd.Series("", index=frame.index)))
    breed1 = pd.to_numeric(frame.get("Breed1"), errors="coerce").fillna(-1)
    breed2 = pd.to_numeric(frame.get("Breed2"), errors="coerce").fillna(-1)
    gender = pd.to_numeric(frame.get("Gender"), errors="coerce").fillna(-1)
    size = pd.to_numeric(frame.get("MaturitySize"), errors="coerce").fillna(-1)
    health = pd.to_numeric(frame.get("Health"), errors="coerce").fillna(-1)
    vacc = pd.to_numeric(frame.get("Vaccinated"), errors="coerce").fillna(-1)
    deworm = pd.to_numeric(frame.get("Dewormed"), errors="coerce").fillna(-1)
    steril = pd.to_numeric(frame.get("Sterilized"), errors="coerce").fillna(-1)

    x["HasName"] = (name.str.strip() != "").astype(int)
    x["NameLength"] = name.str.len()
    x["NameWordCount"] = name.str.split().str.len()
    x["DescriptionLength"] = desc.str.len()
    x["DescriptionWordCount"] = desc.str.split().str.len()
    x["HasSecondBreed"] = (breed2 > 0).astype(int)
    x["SameBreed"] = ((breed1 == breed2) & (breed2 > 0)).astype(int)
    x["BreedPair"] = breed1.astype(int).astype(str) + "_" + breed2.astype(int).astype(str)

    x["AgeLog"] = np.log1p(age)
    x["FeeLog"] = np.log1p(fee)
    x["QuantityLog"] = np.log1p(qty)
    x["PhotoLog"] = np.log1p(photos)
    x["VideoLog"] = np.log1p(videos)
    x["IsFree"] = (fee == 0).astype(int)
    x["IsPaid"] = (fee > 0).astype(int)
    x["IsYoung"] = (age <= 6).astype(int)
    x["IsSenior"] = (age >= 96).astype(int)
    x["IsSmall"] = (size == 1).astype(int)
    x["IsLarge"] = size.isin([3, 4]).astype(int)
    x["IsMale"] = (gender == 1).astype(int)
    x["IsFemale"] = (gender == 2).astype(int)
    x["IsMixedGender"] = (gender == 3).astype(int)
    x["VaccineYes"] = (vacc == 1).astype(int)
    x["VaccineNo"] = (vacc == 2).astype(int)
    x["VaccineUnknown"] = (vacc == 3).astype(int)
    x["DewormYes"] = (deworm == 1).astype(int)
    x["DewormNo"] = (deworm == 2).astype(int)
    x["DewormUnknown"] = (deworm == 3).astype(int)
    x["SterilizationYes"] = (steril == 1).astype(int)
    x["SterilizationNo"] = (steril == 2).astype(int)
    x["SterilizationUnknown"] = (steril == 3).astype(int)
    x["IsHealthy"] = (health == 1).astype(int)
    x["HasMinorHealthIssue"] = (health == 2).astype(int)
    x["HasSeriousHealthIssue"] = (health == 3).astype(int)
    x["TotalCareCompleted"] = x[["VaccineYes", "DewormYes", "SterilizationYes"]].sum(axis=1)
    x["IsMultiplePets"] = (qty > 1).astype(int)
    x["FeePerPet"] = fee / qty
    x["HasPhoto"] = (photos > 0).astype(int)
    x["HasVideo"] = (videos > 0).astype(int)
    x["TotalMedia"] = photos + videos
    # Raw free-text fields are represented by explicit length/presence features above.
    x = x.drop(columns=["Name", "Description"])

    x["Type_Gender"] = x["Type"].astype(str) + "_" + x["Gender"].astype(str)
    x["State_Type"] = x["State"].astype(str) + "_" + x["Type"].astype(str)

    freq_cols = [
        "Breed1", "Breed2", "Type", "Gender", "Color1", "Color2", "Color3",
        "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized",
        "Health", "State", "Type_Gender", "State_Type", "BreedPair"
    ]
    if fit_frequencies:
        frequency_maps = {}
        for c in freq_cols:
            frequency_maps[c] = x[c].astype(str).value_counts().to_dict()
    frequency_maps = frequency_maps or {}
    for c in freq_cols:
        x[c + "_Frequency"] = x[c].astype(str).map(frequency_maps.get(c, {})).fillna(0).astype(float)

    # CatBoost categorical columns are strings, including generated combinations.
    cat_cols = [c for c in CAT_BASE if c in x.columns]
    for c in cat_cols:
        x[c] = x[c].fillna("Unknown").astype(str)
    x = x.replace([np.inf, -np.inf], np.nan).fillna(0)
    return x, frequency_maps, cat_cols

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="Path to train_model_ready.csv")
    ap.add_argument("--out", default="errand_paw_model_output")
    ap.add_argument("--iterations", type=int, default=900)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.data)
    missing = [c for c in BASE_COLUMNS + [TARGET] if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")
    y = pd.to_numeric(df[TARGET], errors="raise").astype(int)
    if not set(y.unique()).issubset({0,1,2,3,4}):
        raise ValueError("AdoptionSpeed must contain only classes 0,1,2,3,4.")

    train_idx, valid_idx = train_test_split(
        np.arange(len(df)), test_size=0.2, random_state=args.seed, stratify=y
    )
    X_train, freq_maps, cat_cols = build_features(df.iloc[train_idx], fit_frequencies=True)
    X_valid, _, _ = build_features(df.iloc[valid_idx], frequency_maps=freq_maps)

    model = CatBoostClassifier(
        loss_function="MultiClass", eval_metric="WKappa",
        iterations=args.iterations, depth=7, learning_rate=0.04,
        random_seed=args.seed, verbose=100, allow_writing_files=False,
        auto_class_weights="Balanced", thread_count=4
    )
    model.fit(X_train, y.iloc[train_idx], cat_features=cat_cols,
              eval_set=(X_valid, y.iloc[valid_idx]), early_stopping_rounds=100,
              verbose=100)
    pred = np.asarray(model.predict(X_valid)).reshape(-1).astype(int)
    report = {
        "validation_rows": int(len(valid_idx)),
        "best_iteration": int(model.get_best_iteration()),
        "accuracy": float(accuracy_score(y.iloc[valid_idx], pred)),
        "macro_f1": float(f1_score(y.iloc[valid_idx], pred, average="macro")),
        "quadratic_weighted_kappa": float(cohen_kappa_score(y.iloc[valid_idx], pred, weights="quadratic")),
        "classification_report": classification_report(y.iloc[valid_idx], pred, output_dict=True, zero_division=0),
        "note": "Single stratified holdout; this is a new model and not a reproduction of undocumented Stage 1C."
    }
    (out / "validation_report.json").write_text(json.dumps(report, indent=2))

    # Refit on all labelled rows using frequency maps learned from all training rows.
    X_all, full_freq_maps, cat_cols = build_features(df, fit_frequencies=True)
    final_model = CatBoostClassifier(
        loss_function="MultiClass", iterations=max(200, int(model.get_best_iteration()) + 1),
        depth=7, learning_rate=0.04, random_seed=args.seed,
        verbose=100, allow_writing_files=False, auto_class_weights="Balanced", thread_count=4
    )
    final_model.fit(X_all, y, cat_features=cat_cols, verbose=100)
    final_model.save_model(str(out / "errand_paw_adoption_model.cbm"))
    metadata = {
        "target": TARGET,
        "classes": [0,1,2,3,4],
        "feature_names": list(X_all.columns),
        "categorical_features": cat_cols,
        "base_columns": BASE_COLUMNS,
        "frequency_maps": full_freq_maps,
        "unseen_category_frequency_fallback": 0,
        "preprocessing_version": "errand-paw-adoptionspeed-v1",
        "training_rows": int(len(df)),
        "validation_seed": args.seed,
        "validation_fraction": 0.2,
        "validation_metrics": {k: report[k] for k in ["accuracy", "macro_f1", "quadratic_weighted_kappa", "best_iteration"]},
        "important_note": "Do not use the old Stage 1C model with this preprocessing. This metadata belongs only to this new model."
    }
    (out / "errand_paw_preprocessing.json").write_text(json.dumps(metadata, indent=2))
    print(json.dumps(report, indent=2))
    print(f"Saved model and metadata to: {out.resolve()}")

if __name__ == "__main__":
    main()
