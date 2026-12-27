# import re
# from .clarification import handle_clarification
# from fastapi import HTTPException
# from .order_actions import handle_order
# from .cart_actions import handle_cart
# from .recommendation import recommend
# from .constraints import extract_constraints
# from .checkout import handle_checkout

# def process_message(db, user, message, memory):

#     text = message.lower().strip().rstrip(".!?")

#     # Empty message
#     if not text:
#         return {
#             "type": "clarification",
#             "message": "What would you like to eat?"
#         }

#     # Reset conversation
#     if text in [
#         "reset",
#         "start over",
#         "reset conversation",
#         "new conversation"
#     ]:
#         memory.reset()

#         return {
#             "type": "reset",
#             "message": "Conversation reset. Your cart is unchanged."
#         }

#     # Greetings
#     # Handle vague food requests
#     vague_requests = {
#     "something nice",
#     "something good",
#     "something tasty",
#     "something delicious",
#     "anything",
#     "whatever",
#     "anything good",
#     "surprise me",
#     "i am hungry",
#     "i'm hungry",
#     "hungry",
#     "recommend something"
# }

#     if text in vague_requests:

#         memory.clear_confirmation()
#         memory.clear_pending_action()

#         return {
#         "type": "clarification",
#         "message": (
#             "What kind of food would you prefer? "
#             "Do you have a cuisine, budget or "
#             "delivery time in mind?"
#         )
#         }
#     if text in ["hi", "hello", "hey"]:

#         return {
#             "type": "greeting",
#             "message": "Hello! What would you like to eat today?"
#         }

#     try:
#             # Resolve pending and ambiguous requests
#         clarification_result = handle_clarification(
#             db,
#             user,
#             text,
#             memory
#         )

#         if clarification_result is not None:
#             return clarification_result

#             # Handle checkout operations
#         checkout_result = handle_checkout(
#             db,
#             user,
#             text,
#             memory
#     )

#         if checkout_result is not None:
#             return checkout_result

#     # Invalidate pending checkout when intent changes
#         if text not in ["view cart", "show cart", "show my cart"]:
#             memory.clear_confirmation()
        


# # Handle unexpected input during checkout
#         if memory.confirmation_id:

#     # Allow viewing the cart without cancelling checkout
#             if text in ["view cart", "show cart", "show my cart"]:
#                 pass

#     # Quantity changes require a fresh checkout
#             elif re.fullmatch(r"\d+", text):

#                 memory.clear_confirmation()

#                 return {
#             "type": "clarification",
#             "message": (
#                 f"Did you want to change the quantity to {text}? "
#                 f"Say 'make it {text}' to update your cart. "
#                 "Please checkout again afterwards."
#                 )
#             }

#     # Invalidate old confirmation before other instructions
#             else:
#                 memory.clear_confirmation()

        
#         # Handle cart operations

#         # Handle order tracking and cancellation
#         order_result = handle_order(
#         db,
#         user,
#         text,
#         memory
#         )

#         if order_result is not None:
#             return order_result
        
#         cart_result = handle_cart(
#         db,
#         user,
#         text,
#         memory
#         )

#         if cart_result is not None:

#             if "message" in cart_result:

#                     return {
#                     "type": cart_result.get(
#                     "type",
#                     "cart_feedback"
#                     ),
#                     "message": cart_result["message"]
#                 }

#             return {
#                 "type": "cart",
#                 "message": f"Cart total: ₹{cart_result['total']}",
#                 "cart": cart_result
#             }

#         # Handle unclear cart commands
#         if re.search(
#             r"^(add|remove|increase|decrease|delete|make it)\b",
#             text
#         ) and not extract_constraints(text):

#             return {
#                 "type": "clarification",
#                 "message": "Which item and quantity do you mean?"
#             }


        



#         # Detect recommendation requests
#         constraints = extract_constraints(text)

#         food_request = re.search(
#             r"\b(food|recommend|suggest|hungry|meal|"
#             r"breakfast|lunch|dinner|snack|something)\b",
#             text
#         )

#         if constraints or food_request:

#             dishes = recommend(
#                 db,
#                 user,
#                 text,
#                 memory
#             )

#             if not dishes:

#                 requested_dish = memory.constraints.get("dish")

#                 if requested_dish:

#                     return {
#             "type": "no_results",
#             "message": (
#                 f"I couldn't find {requested_dish.title()} "
#                 "matching your location, budget and preferences. "
#                 "Would you like to explore alternatives?"
#             )
#         }

#             return {
#         "type": "no_results",
#         "message": (
#             "No matching dishes found. "
#             "Would you like to change your budget "
#             "or delivery time?"
#         )
#     }

#     except HTTPException as e:

#         db.rollback()

#         return {
#             "type": "error",
#             "message": e.detail
#         }




import re
from .clarification import handle_clarification
from fastapi import HTTPException
from .order_actions import handle_order
from .cart_actions import handle_cart
from .recommendation import recommend
from .constraints import extract_constraints
from .checkout import handle_checkout

def process_message(db, user, message, memory):

    text = message.lower().strip().rstrip(".!?")

    # Empty message
    if not text:
        return {
            "type": "clarification",
            "message": "What would you like to eat?"
        }

    # Reset conversation
    if text in [
        "reset",
        "start over",
        "reset conversation",
        "new conversation"
    ]:
        memory.reset()

        return {
            "type": "reset",
            "message": "Conversation reset. Your cart is unchanged."
        }

    # Greetings
    # Handle vague food requests
    vague_requests = {
    "something nice",
    "something good",
    "something tasty",
    "something delicious",
    "anything",
    "whatever",
    "anything good",
    "surprise me",
    "i am hungry",
    "i'm hungry",
    "hungry",
    "recommend something"
}

    if text in vague_requests:

        memory.clear_confirmation()
        memory.clear_pending_action()

        return {
        "type": "clarification",
        "message": (
            "What kind of food would you prefer? "
            "Do you have a cuisine, budget or "
            "delivery time in mind?"
        )
        }
    if text in ["hi", "hello", "hey"]:

        return {
            "type": "greeting",
            "message": "Hello! What would you like to eat today?"
        }

    try:
            # Resolve pending and ambiguous requests
        clarification_result = handle_clarification(
            db,
            user,
            text,
            memory
        )

        if clarification_result is not None:
            return clarification_result

            # Handle checkout operations
        checkout_result = handle_checkout(
            db,
            user,
            text,
            memory
    )

        if checkout_result is not None:
            return checkout_result

        # Preserve checkout while inspecting the cart.
        if memory.confirmation_id and text not in {
            "view cart", "show cart", "show my cart", "my cart", "view my cart"
        }:
            memory.clear_confirmation()
            if text.isdecimal():
                return {
                    "type": "clarification",
                    "message": f"Say 'make it {text}' to change quantity, then checkout again."
                }

        # Handle order tracking and cancellation
        order_result = handle_order(
        db,
        user,
        text,
        memory
        )

        if order_result is not None:
            return order_result
        
        cart_result = handle_cart(
        db,
        user,
        text,
        memory
        )

        if cart_result is not None:

            if "message" in cart_result:

                    return {
                    "type": cart_result.get(
                    "type",
                    "cart_feedback"
                    ),
                    "message": cart_result["message"]
                }

            return {
                "type": "cart",
                "message": f"Cart total: ₹{cart_result['total']}",
                "cart": cart_result
            }

        # Handle unclear cart commands
        if re.search(
            r"^(add|remove|increase|decrease|delete|make it)\b",
            text
        ) and not extract_constraints(text):

            return {
                "type": "clarification",
                "message": "Which item and quantity do you mean?"
            }


        


        
        # Detect recommendation requests
        constraints = extract_constraints(text)

        food_request = re.search(
            r"\b(food|recommend|suggest|hungry|meal|"
            r"breakfast|lunch|dinner|snack|something)\b",
            text
        )

        if constraints or food_request:

            dishes = recommend(
                db,
                user,
                text,
                memory
            )

            if dishes:
                count = len(dishes)
                label = "dish" if count == 1 else "dishes"
                return {
                    "type": "recommendations",
                    "message": f"I found {count} matching {label}.",
                    "dishes": dishes,
                    "constraints": memory.constraints.copy()
                }

            requested = memory.constraints.get("dish")
            subject = requested.title() if requested else "any dishes"
            return {
                "type": "no_results",
                "message": (
                    f"I couldn't find {subject} matching your preferences. "
                    "Would you like to change your budget or delivery time?"
                )
            }

        return {
            "type": "clarification",
            "message": "Would you like food recommendations or help with your cart?"
        }

    except HTTPException as e:

        db.rollback()

        return {
            "type": "error",
            "message": e.detail
        }