"""Loads the trained model and produces text predictions."""

from __future__ import annotations

from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline

from ..config import MODEL_PATH
from ..schemas import PredictResponse


class Predictor:
    """Load trained models and classify text.

    The pipeline bundles TF-IDF vectorization with the classifier, so
    inference runs exactly the same preprocessing steps as training.
    """

    def __init__(self, model_path: Path = MODEL_PATH) -> None:
        self.model_path = model_path
        self.models: dict[str, Pipeline] = {}
        self.labels: list[str] = []
        if model_path.exists():
            artifact = joblib.load(model_path)
            self.labels = artifact["labels"]
            if "models" in artifact:
                self.models = artifact["models"]
            else:
                self.models = {"logistic_regression": artifact["pipeline"]}

    @property
    def is_loaded(self) -> bool:
        """Was the model file found and loaded?"""
        return bool(self.models)

    def predict(self, text: str, model_name: str = "logistic_regression") -> PredictResponse:
        """Return the most likely class for the text from the chosen model."""
        if not self.is_loaded:
            raise RuntimeError(
                "Model is not loaded. Run training first with "
                "'python -m app.modeling.train'."
            )
        if model_name not in self.models:
            available = ", ".join(sorted(self.models))
            raise ValueError(
                f"Model '{model_name}' has not been trained. "
                f"Available models: {available}"
            )

        pipeline = self.models[model_name]
        probabilities = pipeline.predict_proba([text])[0]
        classifier = pipeline.named_steps["clf"]
        best_index = int(probabilities.argmax())
        class_index = int(classifier.classes_[best_index])
        return PredictResponse(
            class_name=self.labels[class_index],
            confidence=round(float(probabilities[best_index]), 4),
            model_name=model_name,
        )