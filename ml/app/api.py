"""REST endpoints for prediction and support ticket handling."""

from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException

from .config import METRICS_PATH
from .modeling.predictor import Predictor
from .routing import route_class
from .schemas import (
    CreateTicketRequest,
    HealthResponse,
    ModelInfoResponse,
    PredictRequest,
    PredictResponse,
    TicketResponse,
)
from .ticket_store import TicketStore

app = FastAPI(
    title="Customer Support Ticket Routing API",
    description="Classifies support tickets and routes them to departments.",
    version="1.0.0",
)

predictor = Predictor()
ticket_store = TicketStore()


def classify(text: str, model_name: str) -> PredictResponse:
    try:
        return predictor.predict(text, model_name)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Service health check: returns true when the model is loaded."""
    return HealthResponse(status="ok", model_loaded=predictor.is_loaded)


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest) -> PredictResponse:
    """Classify a customer message and return class plus confidence score."""
    return classify(request.text, request.model_name)


@app.post("/api/tickets", response_model=TicketResponse, status_code=201)
def create_ticket(request: CreateTicketRequest) -> TicketResponse:
    prediction = classify(request.message, request.model_name)
    return ticket_store.add(request, prediction, route_class(prediction.class_name))


@app.get("/api/tickets", response_model=list[TicketResponse])
def list_tickets() -> list[TicketResponse]:
    return ticket_store.list_all()


@app.get("/api/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: str) -> TicketResponse:
    ticket = ticket_store.get(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket not found: {ticket_id}")
    return ticket


@app.get("/model/info", response_model=ModelInfoResponse)
def model_info() -> ModelInfoResponse:
    """Return cross-validation and test metrics of the trained model."""
    if not METRICS_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail=(
                "No training run yet. Run "
                "'python -m app.modeling.train' first."
            ),
        )

    data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    selected = data["models"][data["selected_model"]]
    return ModelInfoResponse(
        model_name=data["selected_model"],
        trained_at=data["trained_at"],
        cv_f1_mean=selected["cv"]["f1_mean"],
        cv_f1_std=selected["cv"]["f1_std"],
        test_accuracy=selected["test"]["accuracy"],
        test_f1_macro=selected["test"]["f1_macro"],
    )