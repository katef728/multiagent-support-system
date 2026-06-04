"""Order tools."""

from agent.data import ORDERS


def get_order(order_id: str) -> dict:
    order = ORDERS.get(order_id.upper())

    if not order:
        return {"ok": False, "order_id": order_id.upper()}

    return {"ok": True, **order}
