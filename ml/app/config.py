"""Configuration models and project file paths."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

ML_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ML_DIR / "data"
ARTIFACTS_DIR = ML_DIR / "artifacts"
CONFIG_PATH = ML_DIR / "config.json"
MODEL_PATH = ARTIFACTS_DIR / "model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"


class DatasetConfig(BaseModel):
    """Details of the dataset to load."""

    name: str = "PolyAI/banking77"
    split: str = "train"
    text_column: str = "text"
    texts_file: str | None = None


class SplitConfig(BaseModel):
    """Train/test split settings."""

    test_size: float = Field(0.2, gt=0, lt=1)
    random_seed: int = 42


class CrossValidationConfig(BaseModel):
    """Cross-validation settings."""

    folds: int = Field(5, ge=2)
    scoring: str = "f1_macro"
    n_jobs: int = Field(4, ge=1)


class TfidfConfig(BaseModel):
    """TF-IDF text vectorization settings."""

    max_features: int = 5000
    ngram_range: tuple[int, int] = (1, 2)
    min_df: int = 2
    max_df: float = 0.9
    sublinear_tf: bool = False
    stop_words: str | list[str] = "english"
    char_ngrams: bool = True
    char_ngram_range: tuple[int, int] = (3, 6)
    char_max_features: int = 3000


class AppConfig(BaseModel):
    """Full application configuration (mirrors config.json)."""

    dataset: DatasetConfig = DatasetConfig()
    split: SplitConfig = SplitConfig()
    cross_validation: CrossValidationConfig = CrossValidationConfig()
    tfidf: TfidfConfig = TfidfConfig()
    models: dict[str, dict[str, Any]]


def load_config(path: Path = CONFIG_PATH) -> AppConfig:
    """Read config.json and validate it against the Pydantic model."""
    with open(path, encoding="utf-8") as file:
        return AppConfig.model_validate(json.load(file))