"""Refund tools."""

from typing import Optional


def create_return_label(order_id: str, customer_id: Optional[str] = None) -> dict:
    order_id = order_id.upper()

    return {
        "ok": True,
        "order_id": order_id,
        "customer_id": customer_id,
        "label_url": f"https://returns.example/{order_id}",
    }