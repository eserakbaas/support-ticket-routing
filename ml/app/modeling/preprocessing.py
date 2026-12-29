"""Data loading, splitting and TF-IDF feature extraction."""

from __future__ import annotations

import json

from datasets import load_dataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion

from ..config import DATA_DIR, AppConfig


def load_texts_and_labels(config: AppConfig) -> tuple[list[str], list[str]]:
    if config.dataset.texts_file:
        path = DATA_DIR / config.dataset.texts_file
        if not path.is_file():
            raise FileNotFoundError(f"Configured data file not found: {path}")

        texts: list[str] = []
        labels: list[str] = []
        with path.open(encoding="utf-8") as file:
            for line in file:
                row = json.loads(line)
                texts.append(row[config.dataset.text_column])
                labels.append(row["label"])
        return texts, labels

    dataset = load_dataset(config.dataset.name)
    split = dataset[config.dataset.split]
    label_feature = split.features["label"]
    texts = [str(text) for text in split[config.dataset.text_column]]
    labels = [label_feature.int2str(label) for label in split["label"]]
    return texts, labels


def split_data(
    texts: list[str],
    labels: list[str],
    config: AppConfig,
) -> tuple[list[str], list[str], list[str], list[str]]:
    return train_test_split(
        texts,
        labels,
        test_size=config.split.test_size,
        random_state=config.split.random_seed,
        shuffle=True,
        stratify=labels,
    )


def build_tfidf(config: AppConfig) -> TfidfVectorizer | FeatureUnion:
    settings = config.tfidf
    word_vectorizer = TfidfVectorizer(
        ngram_range=settings.ngram_range,
        max_features=settings.max_features,
        min_df=settings.min_df,
        max_df=settings.max_df,
        sublinear_tf=settings.sublinear_tf,
        stop_words=settings.stop_words,
    )
    if not settings.char_ngrams:
        return word_vectorizer

    char_vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=settings.char_ngram_range,
        max_features=settings.char_max_features,
        min_df=settings.min_df,
        max_df=settings.max_df,
        sublinear_tf=settings.sublinear_tf,
    )
    return FeatureUnion([
        ("word", word_vectorizer),
        ("char", char_vectorizer),
    ])
