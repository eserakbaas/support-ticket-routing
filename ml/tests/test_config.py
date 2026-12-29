import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion

from app.config import load_config
from app.modeling.predictor import Predictor
from app.modeling.preprocessing import build_tfidf, load_texts_and_labels
from app.modeling.train import build_model, train_and_evaluate


class FakeClassifier:
    classes_ = np.array([0, 1])


class FakePipeline:
    named_steps = {"clf": FakeClassifier()}

    def __init__(self, probabilities: list[float]) -> None:
        self.probabilities = probabilities

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        return np.array([self.probabilities] * len(texts))


class ModelConfigTests(unittest.TestCase):
    def test_dataset_loader_uses_configured_english_text_column(self) -> None:
        with TemporaryDirectory() as directory:
            data_path = Path(directory) / "sample.jsonl"
            data_path.write_text(
                json.dumps(
                    {
                        "text": "I need help with my card",
                        "label": "card_arrival",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            config = load_config()
            config.dataset.texts_file = data_path.name
            config.dataset.text_column = "text"
            with patch("app.modeling.preprocessing.DATA_DIR", Path(directory)):
                texts, labels = load_texts_and_labels(config)

        self.assertEqual(texts, ["I need help with my card"])
        self.assertEqual(labels, ["card_arrival"])

    def test_logistic_regression_grid_uses_supported_parameters(self) -> None:
        config = load_config()
        parameters = config.models["logistic_regression"]
        unsupported = set(parameters) - set(LogisticRegression().get_params())

        self.assertEqual(unsupported, set())

    def test_missing_configured_dataset_fails_instead_of_falling_back(self) -> None:
        config = load_config()
        config.dataset.texts_file = "data/__missing_test_dataset__.jsonl"

        with self.assertRaises(FileNotFoundError):
            load_texts_and_labels(config)

    def test_tfidf_combines_word_and_character_ngrams(self) -> None:
        config = load_config()
        vectorizer = build_tfidf(config)

        self.assertIsInstance(vectorizer, FeatureUnion)
        vectorizers = dict(vectorizer.transformer_list)
        self.assertIsInstance(vectorizers["word"], TfidfVectorizer)
        self.assertEqual(vectorizers["word"].analyzer, "word")
        self.assertEqual(vectorizers["char"].analyzer, "char_wb")
        self.assertEqual(
            vectorizers["char"].ngram_range,
            config.tfidf.char_ngram_range,
        )

    def test_random_forest_config_builds_supported_classifier(self) -> None:
        config = load_config()
        parameters = config.models["random_forest"]
        unsupported = set(parameters) - set(RandomForestClassifier().get_params())

        self.assertEqual(unsupported, set())
        self.assertIsInstance(
            build_model("random_forest"),
            RandomForestClassifier,
        )

    def test_training_reports_cross_validation_overfit_gap(self) -> None:
        config = load_config()
        config.cross_validation.folds = 2
        config.cross_validation.n_jobs = 1
        config.tfidf.min_df = 1
        config.tfidf.max_df = 1.0
        train_texts = [
            "my card has not arrived",
            "I want a new card",
            "where is my card",
            "my card was not delivered",
            "the transfer has not arrived",
            "the money did not reach the recipient",
            "waiting for the wire transfer",
            "the transfer is delayed",
        ]
        train_labels = ["card_arrival"] * 4 + [
            "transfer_not_received_by_recipient"
        ] * 4

        metrics, _, _ = train_and_evaluate(
            "logistic_regression",
            {"alpha": [1.0], "max_iter": [200], "class_weight": ["balanced"]},
            train_texts,
            train_labels,
            ["my card was not delivered", "the transfer has not arrived yet"],
            ["card_arrival", "transfer_not_received_by_recipient"],
            config,
        )

        candidate = metrics["cv_candidates"][0]
        self.assertEqual(len(metrics["cv_candidates"]), 1)
        self.assertEqual(
            metrics["cv"]["train_validation_gap"],
            candidate["train_validation_gap"],
        )

    def test_predictor_uses_the_requested_model(self) -> None:
        with TemporaryDirectory() as directory:
            model_path = Path(directory) / "model.joblib"
            model_path.touch()
            artifact = {
                "models": {
                    "logistic_regression": FakePipeline([0.9, 0.1]),
                    "random_forest": FakePipeline([0.1, 0.9]),
                },
                "labels": ["class_a", "class_b"],
            }
            with patch("app.modeling.predictor.joblib.load", return_value=artifact):
                predictor = Predictor(model_path)

        prediction = predictor.predict("test", model_name="random_forest")

        self.assertEqual(prediction.class_name, "class_b")
        self.assertEqual(prediction.model_name, "random_forest")


if __name__ == "__main__":
    unittest.main()
