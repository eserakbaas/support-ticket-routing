import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import app.api as api
from app.schemas import PredictResponse
from app.ticket_store import TicketStore


class FakePredictor:
    def predict(self, _text: str, model_name: str) -> PredictResponse:
        return PredictResponse(
            class_name="card_arrival",
            confidence=0.9,
            model_name=model_name,
        )


class TicketApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.patches = (
            patch("app.api.predictor", FakePredictor()),
            patch("app.api.ticket_store", TicketStore()),
        )
        for patcher in self.patches:
            patcher.start()
        self.client = TestClient(api.app)

    def tearDown(self) -> None:
        for patcher in reversed(self.patches):
            patcher.stop()

    def test_create_ticket_classifies_routes_and_stores_model(self) -> None:
        response = self.client.post(
            "/api/tickets",
            json={
                "message": "my card has not arrived",
                "customer_name": " Ada ",
                "model_name": "random_forest",
            },
        )

        self.assertEqual(response.status_code, 201)
        ticket = response.json()
        self.assertEqual(ticket["customer_name"], "Ada")
        self.assertEqual(ticket["model_name"], "random_forest")
        self.assertEqual(ticket["class_name"], "card_arrival")
        self.assertEqual(ticket["department"], "Card Operations")

    def test_tickets_can_be_listed_and_fetched(self) -> None:
        created = self.client.post(
            "/api/tickets",
            json={"message": "my card has not arrived"},
        ).json()

        self.assertEqual(self.client.get("/api/tickets").json(), [created])
        self.assertEqual(
            self.client.get(f"/api/tickets/{created['id']}").json(),
            created,
        )
        self.assertEqual(self.client.get("/api/tickets/TKT-9999").status_code, 404)

    def test_predict_response_does_not_include_unused_alternatives(self) -> None:
        response = self.client.post(
            "/predict",
            json={"text": "my card has not arrived", "model_name": "random_forest"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["class_name"], "card_arrival")
        self.assertNotIn("alternatives", response.json())

    def test_blank_ticket_message_is_rejected(self) -> None:
        response = self.client.post("/api/tickets", json={"message": "   "})

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
