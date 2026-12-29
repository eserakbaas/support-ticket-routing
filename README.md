# Support Ticket Routing

End-to-end machine learning project that classifies customer support
messages into intent segments and routes them to the right department.

A customer writes a short message, the model predicts the intent and the
service maps it to a support department. A Flutter app provides the user
interface on top of a FastAPI backend.

## Architecture

```
[Flutter mobile app]
        |  REST (JSON)
        v
[FastAPI :8000]  --  word/char TF-IDF + Logistic Regression / Random Forest
        |
        v
[PolyAI/banking77 dataset]  --  77 classes, 10,003 samples, English
```

- **Mobile:** Flutter (Android / iOS / Web)
- **API and ML:** Python (FastAPI, Pydantic, scikit-learn, `datasets`)
- **Container:** Docker + Docker Compose

## Repository Layout

```
.
├── mobile_app/        Flutter application
├── ml/                Python ML service and training script
│   ├── app/           API and application settings
│   │   ├── modeling/  Data preparation, training, prediction, reporting
│   │   ├── api.py     FastAPI entry point
│   │   └── ...        Schemas and ticket routing
│   ├── tests/         ML and API tests
│   ├── config.json    Hyperparameters
│   ├── data/          JSONL file with the Banking77 English text field
│   └── artifacts/     Trained model and metrics (generated)
├── docker-compose.yml
└── NOTICE.md          Dataset attribution
```

## Quick Start (Docker)

```bash
# 1. Train the models (requires ml/data/banking77.jsonl)
docker compose run --rm api python -m app.modeling.train

# 2. Start the services
docker compose up --build
```

Interactive API docs: http://localhost:8000/docs

## Local Development

### FastAPI service (Python)

```bash
cd ml
python -m venv .venv
.venv\Scripts\activate        # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
# data/banking77.jsonl must exist; training only uses the "text" field
python -m app.modeling.train  # trains models and writes to artifacts/
uvicorn app.api:app --reload  # start the ML service
```

### Flutter app

```bash
cd mobile_app
flutter pub get
flutter run
```

> The Android emulator reaches the API at `http://10.0.2.2:8000`. On a
> physical device, pass your machine's local IP with
> `--dart-define=API_URL=http://IP:8000`.
> The model is trained on English messages; the mobile UI is in Turkish.

## API Endpoints

### FastAPI (:8000)

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/tickets` | New ticket: `{message, customer_name?, model_name?}` → class + department + confidence |
| GET | `/api/tickets` | All tickets (most recent first) |
| GET | `/api/tickets/{id}` | Single ticket |
| POST | `/predict` | Text classification: `{text, model_name?}` → class + confidence (`logistic_regression` default, `random_forest` optional) |
| GET | `/model/info` | Training metrics (CV mean ± std, test scores) |

## Configuration (`ml/config.json`)

All hyperparameters live in `config.json` rather than in code:

- `dataset`: dataset name, split, text field (`text_column`) and local text
  file (`texts_file`; the model uses the `text` and `label` fields)
- `split`: test ratio and random seed (shuffled + stratified split)
- `cross_validation`: number of folds (5), metric (`f1_macro`) and parallel
  grid search job count (`n_jobs`, keeps RAM usage bounded)
- `tfidf`: word and char_wb n-gram TF-IDF settings, feature limits and
  English stop words
- `models`: hyperparameter grid per model (selected with GridSearchCV);
  `dummy_baseline`, `logistic_regression` and `random_forest` are compared
  under the same protocol, and the real models are selectable in the app

## Modelling Protocol

| Requirement | Implementation |
|---|---|
| Justified success metric | **F1 (macro)** for a 77-class imbalanced problem; class balance preserved by **stratified splitting** |
| EDA | Training set only (`app/modeling/train.py`, `eda_sinif_dagilimi.png`) |
| Data split | Shuffled + stratified 80/20 |
| Preprocessing | TF-IDF inside the pipeline, learned from training data only (no leakage) |
| Baseline | DummyClassifier (stratified) compared under the same protocol |
| Hyperparameter selection | GridSearchCV + StratifiedKFold(5), metric `f1_macro` |
| Overfitting check | Train vs test accuracy reported in `metrics.json` |
| Result uncertainty | CV results as **mean ± standard deviation** (`model_karsilastirma.png`) |
| Test set | Evaluated **once**, after model selection |
| Error analysis | Per-class F1 and the five weakest classes in `metrics.json` |
| Explainability | Most important TF-IDF words (`top_features`, model card input) |
| Model registry | `artifacts/model.joblib` (selectable Logistic Regression and Random Forest pipelines) |

## Results

Measured on the Banking77 training split (10,003 samples, 8,002 train /
2,001 test):

| Model | CV F1 (macro) | Test accuracy | Test F1 (macro) |
|---|---|---|---|
| Dummy baseline | 0.0143 ± 0.0035 | 0.0075 | 0.0082 |
| **Logistic Regression** | **0.8815 ± 0.0038** | **0.8976** | **0.8979** |
| Random Forest | 0.8352 ± 0.0017 | 0.8426 | 0.8435 |

Logistic Regression was selected on the mean cross-validated `f1_macro`.

## Dataset

Built on the [Banking77 dataset](https://huggingface.co/datasets/PolyAI/banking77)
by PolyAI, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Free to use with
attribution. See [NOTICE.md](NOTICE.md) for the citation.