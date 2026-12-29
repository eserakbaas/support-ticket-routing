"""Keep support tickets in memory while the service is running."""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock

from .schemas import CreateTicketRequest, PredictResponse, TicketResponse


class TicketStore:
    def __init__(self) -> None:
        self._tickets: list[TicketResponse] = []
        self._next_id = 0
        self._lock = Lock()

    def add(
        self,
        request: CreateTicketRequest,
        prediction: PredictResponse,
        department: str,
    ) -> TicketResponse:
        with self._lock:
            self._next_id += 1
            ticket = TicketResponse(
                id=f"TKT-{self._next_id:04d}",
                customer_name=request.customer_name,
                message=request.message,
                model_name=prediction.model_name,
                class_name=prediction.class_name,
                department=department,
                confidence=prediction.confidence,
                status="routed",
                created_at=datetime.now(timezone.utc),
            )
            self._tickets.append(ticket)
            return ticket

    def list_all(self) -> list[TicketResponse]:
        with self._lock:
            return list(reversed(self._tickets))

    def get(self, ticket_id: str) -> TicketResponse | None:
        with self._lock:
            return next(
                (ticket for ticket in self._tickets if ticket.id == ticket_id),
                None,
            )
