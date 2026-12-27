import re
from fastapi import HTTPException
from ..services.tools import execute


def handle_order(db, user, message, memory):

    text = message.lower().strip().rstrip(".!?")

    track = re.fullmatch(
        r"(?:track|where is|status of|check)"
        r"(?: my)? order(?: #?(\d+))?",
        text
    )

    cancel = re.fullmatch(
        r"cancel(?: my)? order(?: #?(\d+))?",
        text
    )

    if not track and not cancel:
        return None

    match = track or cancel

    # Use explicit order ID or conversation memory
    order_id = (
        int(match.group(1))
        if match.group(1)
        else memory.last_order_id
    )

    if not order_id:
        return {
            "type": "clarification",
            "message": "Please provide your order ID."
        }

    try:

        # Track order
        if track:

            result = execute(
                db,
                user,
                "track_order",
                {"order_id": order_id}
            )

            status = result["status"]

            messages = {
                "PLACED": "Your order has been placed.",
                "ACCEPTED": "The restaurant accepted your order.",
                "PREPARING": "Your food is being prepared.",
                "OUT_FOR_DELIVERY": "Your order is out for delivery.",
                "DELIVERED": "Your order has been delivered.",
                "CANCELLED": "Your order has been cancelled."
            }

            return {
                "type": "order_tracking",
                "message": messages.get(status, status),
                "order": result
            }

        # Cancel order
        if cancel:

            result = execute(
                db,
                user,
                "cancel_order",
                {"order_id": order_id}
            )

            return {
                "type": "order_cancelled",
                "message": f"Order #{order_id} cancelled successfully.",
                "order": result
            }

    except HTTPException as e:

        db.rollback()

        return {
            "type": "error",
            "message": e.detail
        }