"""Helpers that prepare training results and charts."""

from __future__ import annotations

from collections import Counter
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.pipeline import Pipeline

from ..config import ARTIFACTS_DIR


def run_eda(texts: list[str], labels: list[str]) -> dict[str, Any]:
    word_counts = [len(text.split()) for text in texts]
    class_counts = Counter(labels)
    summary = {
        "sample_count": len(texts),
        "class_count": len(class_counts),
        "average_word_count": round(float(np.mean(word_counts)), 1),
        "shortest_text_words": int(np.min(word_counts)),
        "longest_text_words": int(np.max(word_counts)),
        "empty_text_count": sum(not text.strip() for text in texts),
        "class_distribution_min": int(min(class_counts.values())),
        "class_distribution_max": int(max(class_counts.values())),
    }

    sorted_classes = sorted(class_counts.items(), key=lambda item: item[1], reverse=True)
    figure, axis = plt.subplots(figsize=(16, 5))
    axis.bar(
        [name for name, _ in sorted_classes],
        [count for _, count in sorted_classes],
        color="#1976D2",
    )
    axis.set_xlabel("Class")
    axis.set_ylabel("Sample count")
    axis.set_title("Class distribution of the training set - Banking77")
    axis.tick_params(axis="x", rotation=90, labelsize=6)
    figure.tight_layout()
    figure.savefig(ARTIFACTS_DIR / "eda_sinif_dagilimi.png", dpi=150)
    plt.close(figure)
    return summary


def top_features(pipeline: Pipeline, count: int = 10) -> dict[str, float]:
    classifier = pipeline.named_steps["clf"]
    feature_names = pipeline.named_steps["tfidf"].get_feature_names_out()

    if hasattr(classifier, "feature_importances_"):
        importances = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        coefficients = np.abs(classifier.coef_)
        importances = coefficients.mean(axis=0)
    else:
        return {}

    top_indices = importances.argsort()[::-1][:count]
    return {
        str(feature_names[index]): round(float(importances[index]), 4)
        for index in top_indices
    }


def save_confusion_matrix_chart(
    model_name: str,
    matrix: np.ndarray,
    labels: list[str],
) -> None:
    figure, axis = plt.subplots(figsize=(18, 15))
    image = axis.imshow(matrix, cmap="Blues")
    axis.set_xlabel("Predicted class")
    axis.set_ylabel("True class")
    axis.set_title(f"Confusion matrix - {model_name} (test set)")
    axis.set_xticks(range(len(labels)))
    axis.set_yticks(range(len(labels)))
    axis.set_xticklabels(labels, rotation=90, fontsize=6)
    axis.set_yticklabels(labels, fontsize=6)
    figure.colorbar(image, ax=axis, shrink=0.7)
    figure.tight_layout()
    figure.savefig(ARTIFACTS_DIR / f"karisiklik_matrisi_{model_name}.png", dpi=150)
    plt.close(figure)


def save_comparison_chart(results: dict[str, dict[str, Any]]) -> None:
    names = list(results)
    means = [results[name]["cv"]["f1_mean"] for name in names]
    stds = [results[name]["cv"]["f1_std"] for name in names]
    colors = ["#90A4AE", "#1976D2", "#43A047", "#FB8C00"]

    figure, axis = plt.subplots(figsize=(9, 5))
    axis.bar(names, means, yerr=stds, capsize=6, color=colors[: len(names)])
    axis.set_ylabel("F1 score (macro)")
    axis.set_title("Model comparison - cross-validation (mean ± std)")
    axis.set_ylim(0, 1.05)
    for index, (mean, std) in enumerate(zip(means, stds)):
        axis.text(index, mean + std + 0.03, f"{mean:.3f} ± {std:.3f}", ha="center")
    figure.tight_layout()
    figure.savefig(ARTIFACTS_DIR / "model_karsilastirma.png", dpi=150)
    plt.close(figure)
