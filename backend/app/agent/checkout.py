from fastapi import HTTPException
from ..services.tools import execute
from .cart_validation import validate_cart_constraints

def handle_checkout(db, user, message, memory):

    text = message.lower().strip().rstrip(".!?")

    try:

        # Step 1: Preview order
        if text in [
        "checkout",
        "check out",
        "place order",
        "place my order",
        "preview order",
        "preview",
        "preview my order",
        "order preview",
        "proceed to checkout",
        "go to checkout",
        "review order",
        "review my order",
        "show order summary"
        ]:

            memory.clear_confirmation()

# Revalidate cart before generating confirmation
            validate_cart_constraints(db, user, memory)

            preview = execute(
                db,
                user,
                "preview_order",
                {
                    "request_budget": memory.constraints.get("limit")
                }
            )

            memory.confirmation_id = preview["confirmation_id"]

            total = preview["cart"]["total"]

            return {
                "type": "order_preview",
                "message": (
                    f"Your order total is ₹{total}. "
                    "Would you like to confirm?"
                ),
                "cart": preview["cart"],
                "expires_at": preview["expires_at"]
            }

        # Step 2: Decline pending confirmation
        if text in [
    "no",
    "nope",
    "decline",
    "cancel checkout",
    "never mind",
    "don't proceed",
    "stop checkout"
                ]:

            if not memory.confirmation_id:
                return {
                        "type": "clarification",
                        "message": "There is no pending checkout to cancel."
                }

            memory.clear_confirmation()

            return {
                "type": "checkout_cancelled",
                "message": "Checkout cancelled. Your cart is unchanged."
            }

        # Step 3: Confirm order
        if text in [
            "yes",
            "confirm",
            "confirm order",
            "yes confirm",
            "proceed"
        ]:

            if not memory.confirmation_id:

                return {
                    "type": "clarification",
                    "message": "Please preview your order first."
                }

            # Revalidate before final order placement
            validate_cart_constraints(db, user, memory)
            result = execute(
                db,
                user,
                "place_order",
                {
                    "confirmation_id": memory.confirmation_id,
                    "confirm_over_2000":
                        memory.awaiting_second_confirmation
                }
            )

            # Step 4: Expensive order confirmation
            if result["status"] == "SECOND_CONFIRMATION_REQUIRED":

                memory.confirmation_id = result["confirmation_id"]

                memory.awaiting_second_confirmation = True

                return {
                    "type": "second_confirmation",
                    "message": (
                        f"Your order exceeds ₹2,000. "
                        f"Please confirm again to spend ₹{result['total']}."
                    )
                }

            # Step 5: Successful order
            memory.last_order_id = result["order_id"]

            memory.clear_confirmation()

            return {
                "type": "order_placed",
                "message": (
                    f"Order #{result['order_id']} "
                    "placed successfully."
                ),
                "order": result
            }

        return None

    except HTTPException as e:

        db.rollback()

        memory.clear_confirmation()

        return {
            "type": "error",
            "message": e.detail
        }