"""Route a predicted class to a support department."""

from __future__ import annotations

from collections.abc import Sequence


DEFAULT_DEPARTMENT = "General Support"
ROUTING_RULES: Sequence[tuple[Sequence[str], str]] = (
    (
        (
            "lost", "stolen", "fraud", "dispute", "pin", "passcode", "password",
            "compromised", "blocked", "verify", "identity",
        ),
        "Security & Disputes",
    ),
    (("exchange", "currency", "fiat", "rate"), "Foreign Exchange"),
    (("account", "personal", "beneficiary", "country", "limit"), "Account Management"),
    (
        (
            "transfer", "payment", "pay", "top_up", "refund", "cash", "withdrawal",
            "receiving_money", "direct_debit", "charge", "fee", "declined",
            "pending", "transaction",
        ),
        "Payments & Transfers",
    ),
    (
        (
            "card", "virtual", "physical", "visa", "mastercard", "contactless",
            "atm", "disposable",
        ),
        "Card Operations",
    ),
)


def route_class(class_name: str) -> str:
    normalized = class_name.lower()
    for keywords, department in ROUTING_RULES:
        if any(keyword in normalized for keyword in keywords):
            return department
    return DEFAULT_DEPARTMENT
