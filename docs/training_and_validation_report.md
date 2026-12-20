# Training and Validation Report

## Training Eligibility

Training preparation reads `data/processed/training_observations.csv`.

Current observed values:

- Total observations: 0
- Verified flood labels: 0
- Verified non-flood labels: 0
- Unknown labels: 0
- Training status: blocked

## Model Results

No model has been trained. Therefore no accuracy, precision, recall, F1, ROC-AUC, or confusion matrix is available.

## Validation

Valid training requires at least 20 verified observations, five observations in each label class, and spatial/temporal separation suitable for leakage prevention. Random train/test splitting should be replaced with explicit spatial or event-based validation for operational use.
