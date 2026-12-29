"""Train, compare and persist the Banking77 models.

Usage: python -m app.modeling.train
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import joblib
from sklearn.base import ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from ..config import ARTIFACTS_DIR, METRICS_PATH, MODEL_PATH, AppConfig, load_config
from .preprocessing import build_tfidf, load_texts_and_labels, split_data
from .reporting import (
    run_eda,
    save_comparison_chart,
    save_confusion_matrix_chart,
    top_features,
)


def build_model(name: str) -> ClassifierMixin:
    """Build the default classifier for the given model name."""
    if name == "dummy_baseline":
        return DummyClassifier()
    if name == "logistic_regression":
        return LogisticRegression()
    if name == "random_forest":
        return RandomForestClassifier()
    raise ValueError(f"Unknown model name: {name}")


def train_and_evaluate(
    name: str,
    params: dict[str, Any],
    train_texts: list[str],
    train_labels: list[str],
    test_texts: list[str],
    test_labels: list[str],
    config: AppConfig,
) -> tuple[dict[str, Any], GridSearchCV, LabelEncoder]:
    """Train one model under the shared protocol and compute all metrics.

    TF-IDF preprocessing is defined inside the pipeline and is learned from
    the training data only, so there is no test data leakage. Hyperparameters
    are selected with GridSearchCV using cross-validation.
    """
    pipeline = Pipeline([
        ("tfidf", build_tfidf(config)),
        ("clf", build_model(name)),
    ])
    # GridSearchCV keys must reference the pipeline step name: clf__...
    # Scalar values are wrapped into single-element lists automatically.
    param_grid = {
        f"clf__{key}": value if isinstance(value, list) else [value]
        for key, value in params.items()
    }
    cross_validation = StratifiedKFold(
        n_splits=config.cross_validation.folds,
        shuffle=True,
        random_state=config.split.random_seed,
    )
    search = GridSearchCV(
        pipeline,
        param_grid=param_grid,
        cv=cross_validation,
        scoring=config.cross_validation.scoring,
        n_jobs=config.cross_validation.n_jobs,
        refit=True,
        return_train_score=True,
    )
    # Classifiers expect integer class labels (0..n-1); LabelEncoder maps
    # class names (e.g. card_arrival) to integers. Dummy, Random Forest and
    # Logistic Regression all accept the same protocol.
    label_encoder = LabelEncoder()
    encoded_train_labels = label_encoder.fit_transform(train_labels)
    search.fit(train_texts, encoded_train_labels)

    best_index = search.best_index_
    cv_results = search.cv_results_
    cv_candidates = []
    for params, train_score, validation_score in zip(
        cv_results["params"],
        cv_results["mean_train_score"],
        cv_results["mean_test_score"],
    ):
        gap = float(train_score - validation_score)
        cv_candidates.append({
            "params": params,
            "train_f1_mean": round(float(train_score), 4),
            "validation_f1_mean": round(float(validation_score), 4),
            "train_validation_gap": round(gap, 4),
        })
        print(
            f"      CV train={train_score:.4f} | "
            f"validation={validation_score:.4f} | gap={gap:+.4f} | "
            f"params={params}"
        )

    # Predictions come back as integers and are mapped to class names.
    y_test_pred = label_encoder.inverse_transform(search.predict(test_texts))
    test_report = classification_report(
        test_labels, y_test_pred, output_dict=True, zero_division=0
    )

    metrics: dict[str, Any] = {
        "best_params": search.best_params_,
        "cv": {
            "scoring": config.cross_validation.scoring,
            "folds": config.cross_validation.folds,
            "train_f1_mean": round(
                float(cv_results["mean_train_score"][best_index]), 4
            ),
            "train_f1_std": round(
                float(cv_results["std_train_score"][best_index]), 4
            ),
            "f1_mean": round(
                float(cv_results["mean_test_score"][best_index]), 4
            ),
            "f1_std": round(
                float(cv_results["std_test_score"][best_index]), 4
            ),
            "train_validation_gap": round(
                float(
                    cv_results["mean_train_score"][best_index]
                    - cv_results["mean_test_score"][best_index]
                ),
                4,
            ),
        },
        "cv_candidates": cv_candidates,
        # Overfitting check: train vs test accuracy
        "train_accuracy": round(
            float(accuracy_score(encoded_train_labels, search.predict(train_texts))),
            4,
        ),
        "test": {
            "accuracy": round(float(test_report["accuracy"]), 4),
            "f1_macro": round(float(test_report["macro avg"]["f1-score"]), 4),
            "f1_weighted": round(
                float(test_report["weighted avg"]["f1-score"]), 4
            ),
        },
    }

    per_class_f1 = {
        key: round(value["f1-score"], 4)
        for key, value in test_report.items()
        if key not in ("accuracy", "macro avg", "weighted avg")
    }
    worst_classes = sorted(per_class_f1.items(), key=lambda item: item[1])[:5]
    metrics["error_analysis"] = {
        "lowest_f1_classes": [
            {"class_name": key, "f1": value} for key, value in worst_classes
        ],
        "per_class_f1": per_class_f1,
    }

    # Explainability: the words that influence the model the most
    metrics["top_features"] = top_features(search.best_estimator_)

    return metrics, search, label_encoder


def main() -> None:
    """Main flow of the training script."""
    config = load_config()
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"1/5 Loading dataset: {config.dataset.name} ({config.dataset.split})")
    texts, labels = load_texts_and_labels(config)

    print("2/5 Shuffling data and performing a stratified split...")
    train_texts, test_texts, train_labels, test_labels = split_data(
        texts, labels, config
    )

    print("3/5 Running exploratory data analysis (EDA) on the training set...")
    eda = run_eda(train_texts, train_labels)

    print("4/5 Training and comparing all models under the same protocol...")
    results: dict[str, dict[str, Any]] = {}
    trained_models: dict[str, Pipeline] = {}
    best_model: tuple[str, GridSearchCV, LabelEncoder] | None = None
    for name, params in config.models.items():
        print(f"   - training {name}...")
        metrics, search, label_encoder = train_and_evaluate(
            name, params, train_texts, train_labels,
            test_texts, test_labels, config,
        )
        results[name] = metrics
        if name != "dummy_baseline":
            trained_models[name] = search.best_estimator_
            if best_model is None or search.best_score_ > best_model[1].best_score_:
                best_model = (name, search, label_encoder)

    if best_model is None:
        raise RuntimeError("At least one real model (excluding the baseline) must be defined.")
    selected_name, best_search, best_encoder = best_model

    print("5/5 Saving results and models...")
    y_test_pred = best_encoder.inverse_transform(best_search.predict(test_texts))
    label_list = list(best_encoder.classes_)
    matrix = confusion_matrix(test_labels, y_test_pred, labels=label_list)
    save_confusion_matrix_chart(selected_name, matrix, label_list)
    save_comparison_chart(results)

    # All real models are saved so they can be selected in the mobile app.
    joblib.dump(
        {
            "models": trained_models,
            "labels": label_list,
        },
        MODEL_PATH,
    )

    metrics_payload = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": config.dataset.name,
            "split": config.dataset.split,
            "total_samples": len(texts),
            "num_classes": len(set(labels)),
        },
        "split": {
            "strategy": "shuffled + stratified",
            "train_size": len(train_texts),
            "test_size": len(test_labels),
            "test_ratio": config.split.test_size,
            "random_seed": config.split.random_seed,
        },
        "eda": eda,
        "models": results,
        "selected_model": selected_name,
        "selection_criterion": (
            f"mean cross-validated {config.cross_validation.scoring}"
        ),
        "labels": label_list,
    }
    METRICS_PATH.write_text(
        json.dumps(metrics_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n--- Summary ---")
    for name, metrics in results.items():
        print(
            f"{name:22s} "
            f"CV F1: {metrics['cv']['f1_mean']:.4f} ± {metrics['cv']['f1_std']:.4f} | "
            f"Test accuracy: {metrics['test']['accuracy']:.4f} | "
            f"Test F1(macro): {metrics['test']['f1_macro']:.4f}"
        )
    print(f"\nSelected model: {selected_name}")
    print(
        "Saved: artifacts/model.joblib, metrics.json, "
        "eda_sinif_dagilimi.png, model_karsilastirma.png, karisiklik_matrisi_*.png"
    )


if __name__ == "__main__":
    main()