# Future Flood Prediction

Future flood prediction uses environmental inputs available before a prediction timestamp to predict a verified outcome over the subsequent 24-hour window.

No model is trained or persisted until the training CSV contains sufficient real observations with separate verified flood and non-flood outcomes.

The API will not create probability predictions without a real trained model.
