# Current Flood Detection

Current flood detection is distinct from future flood prediction.

The system only accepts a verified label of `1` or `0` for a real satellite observation or validated historical extent. Unknown observations are not used for training or described as confirmed non-flood observations.

As of the current implementation, no verified labels or trained current-flood model are available. Prediction requests return `MODEL_UNAVAILABLE` unless a real trained model has been persisted.
