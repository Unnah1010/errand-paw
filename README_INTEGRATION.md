# ERRAND PAW — fundraising + experimental adoption predictor

## Repository layout
Keep the existing `model.py` and database. Add these files:
- `app.py` (integrated version in this package)
- `adoption_inference.py`
- `train_adoption_model.py`
- `models/errand_paw_adoption_model.cbm`
- `models/errand_paw_preprocessing.json`

Add `catboost>=1.2,<2.0` to the existing `requirements.txt`; keep every current dependency.

The integrated app preserves the original fundraising database tables and workflows. The prediction form requires PetFinder numeric codes. Defaults are only placeholders and must be replaced with actual pet information before prediction.

Validation on one stratified 20% holdout: accuracy 0.4131, macro-F1 0.3620, quadratic weighted kappa 0.3791. This is experimental and not production-grade. It does not guarantee adoption timing.
