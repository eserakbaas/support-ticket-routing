"""REST API request/response models (Pydantic schemas)."""

from datetime import datetime

from pydantic import BaseModel, Field
from pydantic import field_validator


class PredictRequest(BaseModel):
    """Prediction request: the customer message to classify."""

    text: str = Field(..., min_length=1, max_length=1000, description="Customer message")
    model_name: str = "logistic_regression"


class CreateTicketRequest(BaseModel):
    """New support ticket submitted from the mobile app."""

    message: str = Field(..., min_length=1, max_length=1000)
    customer_name: str = ""
    model_name: str = "logistic_regression"

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message field cannot be empty.")
        return value

    @field_validator("customer_name")
    @classmethod
    def clean_customer_name(cls, value: str) -> str:
        return value.strip()


class PredictResponse(BaseModel):
    """Prediction response: class, confidence score and model used."""

    class_name: str
    confidence: float = Field(..., ge=0, le=1)
    model_name: str


class TicketResponse(BaseModel):
    """Classified support ticket routed to a department."""

    id: str
    customer_name: str = ""
    message: str
    model_name: str
    class_name: str
    department: str
    confidence: float = Field(..., ge=0, le=1)
    status: str
    created_at: datetime


class HealthResponse(BaseModel):
    """Service health check response."""

    status: str
    model_loaded: bool


class ModelInfoResponse(BaseModel):
    """Summary information about the trained model."""

    model_name: str
    trained_at: str | None = None
    cv_f1_mean: float | None = None
    cv_f1_std: float | None = None
    test_accuracy: float | None = None
    test_f1_macro: float | None = None