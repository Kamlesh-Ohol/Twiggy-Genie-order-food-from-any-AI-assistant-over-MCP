# import re
# from fastapi import HTTPException
# from ..services.tools import execute


# POSITIONS = {
#     "first": 1,
#     "second": 2,
#     "third": 3,
#     "fourth": 4,
#     "fifth": 5
# }

# NUMBERS = {
#     "one": 1,
#     "two": 2,
#     "three": 3,
#     "four": 4,
#     "five": 5
# }


# def handle_cart(db, user, message, memory):

#     text = message.lower().strip().rstrip(".!?")

#     budget = memory.constraints.get("limit")

#     try:

#         # View cart
#         if text in ["view cart", "show cart", "show my cart"]:
#             return execute(db, user, "view_cart", {})

#         # Clear cart
#         if text in ["clear cart", "clear my cart", "empty cart"]:
#             return execute(db, user, "clear_cart", {})
#         # ________yeah mera area
# # Handle quantity followed by dish name
#         quantity_match = re.fullmatch(r"(\d+)\s+([a-z][a-z\s()-]*)",text)

#         if quantity_match:

#             quantity = int(quantity_match.group(1))

#             dish_name = quantity_match.group(2).strip()

#         if not 1 <= quantity <= 100:
#             return {
#             "message": "Quantity must be between 1 and 100."
#             }

#         cart = execute(db, user, "view_cart", {})

#         matches = [
#             item
#             for item in cart["items"]
#             if dish_name in item["name"].lower()
#         ]

#         if len(matches) > 1:
#             return {
#             "message": "Multiple dishes match. Please specify the dish."
#         }

#         if len(matches) == 1:

#             item = matches[0]

#             return execute(
#             db,
#             user,
#             "update_cart",
#             {
#                 "dish_id": item["dish_id"],
#                 "quantity": quantity,
#                 "request_budget": budget
#             }
#             )

#     # Allow delivery-time requests to reach the controller
#         if re.fullmatch(r"min(?:ute)?s?", dish_name):
#             return None

#         return {
#             "message": "That dish is not currently in your cart."
#         }

#         # ________yeah mera area
#         # Add recommended dish
#         match = re.fullmatch(
#             r"add (?:the )?(first|second|third|fourth|fifth|\d+)"
#             r"(?: one)?(?: to (?:my )?cart)?",
#             text
#         )

#         if match:

#             value = match.group(1)

#             position = (
#                 int(value) if value.isdigit()
#                 else POSITIONS[value]
#             )

#             dish = memory.get_recommendation(position)

#             if not dish:
#                 return {
#                     "message": "Please select a valid recommendation."
#                 }

#             return execute(
#                 db,
#                 user,
#                 "add_to_cart",
#                 {
#                     "dish_id": dish["dish_id"],
#                     "quantity": 1,
#                     "request_budget": budget
#                 }
#             )

#         # Identify quantity modification
#         match = re.fullmatch(
#             r"make it (one|two|three|four|five|\d+)",
#             text
#         )

#         remove_one = text in [
#             "remove one",
#             "remove 1",
#             "decrease quantity"
#         ]

#         if match or remove_one:

#             cart = execute(db, user, "view_cart", {})

#             if not cart["items"]:
#                 return {"message": "Your cart is empty."}

#             if len(cart["items"]) > 1:
#                 return {
#                     "message": "Which item would you like to modify?"
#                 }

#             item = cart["items"][0]

#             if remove_one:
#                 quantity = item["quantity"] - 1

#             else:
#                 value = match.group(1)

#                 quantity = (
#                     int(value) if value.isdigit()
#                     else NUMBERS[value]
#                 )

#             if not 0 <= quantity <= 100:
#                 return {
#                     "message": "Quantity must be between 0 and 100."
#                 }

#             return execute(
#                 db,
#                 user,
#                 "update_cart",
#                 {
#                     "dish_id": item["dish_id"],
#                     "quantity": quantity,
#                     "request_budget": budget
#                 }
#             )

#         # Message is not a recognized cart command
#         return None

#     except HTTPException as e:
#         db.rollback()
#         return {"message": e.detail}

import re

from fastapi import HTTPException
from ..services.tools import execute


POSITIONS = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5
}


NUMBERS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5
}


def handle_cart(db, user, message, memory):

    text = message.lower().strip().rstrip(".!?")

    budget = memory.constraints.get("limit")

    try:

        # ___MY code:
                # Direct quantity update from frontend
        direct_update = re.fullmatch(
            r"set quantity ([a-z0-9_-]+) (\d{1,3})",
            text
        )

        if direct_update:

            dish_id = direct_update.group(1)

            quantity = int(direct_update.group(2))

            if not 0 <= quantity <= 100:
                return {
                    "message": "Quantity must be between 0 and 100."
                }

            cart = execute(
                db,
                user,
                "view_cart",
                {}
            )

            item = next(
                (
                    item for item in cart["items"]
                    if item["dish_id"].lower() == dish_id
                ),
                None
            )

            if item is None:
                return {
                    "message": "This item is no longer in your cart."
                }

            return execute(
                db,
                user,
                "update_cart",
                {
                    "dish_id": item["dish_id"],
                    "quantity": quantity,
                    "request_budget": budget
                }
            )

        # -------my code

        # =====================================
        # 1. View cart
        # =====================================

        if text in [
            "view cart",
            "show cart",
            "show my cart",
            "my cart",
            "view my cart"
        ]:

            return execute(
                db,
                user,
                "view_cart",
                {}
            )

        # =====================================
        # 2. Clear cart
        # =====================================

        if text in [
            "clear cart",
            "clear my cart",
            "empty cart",
            "empty my cart"
        ]:

            return execute(
                db,
                user,
                "clear_cart",
                {}
            )

        # =====================================
        # 3. Add recommended dish
        # =====================================

        match = re.fullmatch(
            r"add (?:the )?(first|second|third|fourth|fifth|\d+)"
            r"(?: one)?(?: to (?:my )?cart)?",
            text
        )

        if match:

            value = match.group(1)

            position = (
                int(value)
                if value.isdigit()
                else POSITIONS[value]
            )

            dish = memory.get_recommendation(position)

            if not dish:
                return {
                    "message": "Please select a valid recommendation."
                }

            return execute(
    db,
    user,
    "add_to_cart",
    {
        "dish_id": dish["dish_id"],
        "quantity": dish.get("quantity", 1),
        "request_budget": budget
    }
)

        # =====================================
        # 4. Quantity with dish name
        # Example: 2 pav bhaji
        # =====================================

        quantity_match = re.fullmatch(
            r"(\d+)\s+([a-z][a-z\s()-]*)",
            text
        )

        if quantity_match:

            quantity = int(quantity_match.group(1))

            dish_name = quantity_match.group(2).strip()

            # Ignore time and budget expressions
            if re.fullmatch(
                r"min(?:ute)?s?|hours?|rupees?|rs",
                dish_name
            ):
                return None

            # Validate quantity
            if not 1 <= quantity <= 100:
                return {
                    "message": "Quantity must be between 1 and 100."
                }

            cart = execute(
                db,
                user,
                "view_cart",
                {}
            )

            if not cart["items"]:
                return {
                    "message": "Your cart is empty."
                }

            matches = [
                item
                for item in cart["items"]
                if dish_name in item["name"].lower()
            ]

            if len(matches) > 1:
                return {
                    "message": (
                        "Multiple dishes match. "
                        "Please specify the dish."
                    )
                }

            if len(matches) == 1:

                item = matches[0]

                return execute(
                    db,
                    user,
                    "update_cart",
                    {
                        "dish_id": item["dish_id"],
                        "quantity": quantity,
                        "request_budget": budget
                    }
                )

            return {
                "message": "That dish is not currently in your cart."
            }

        # =====================================
        # 5. Modify quantity
        # Example: Make it two
        # =====================================

        match = re.fullmatch(
            r"make it (one|two|three|four|five|\d+)",
            text
        )

        remove_one = text in [
            "remove one",
            "remove 1",
            "decrease quantity"
        ]

        if match or remove_one:

            cart = execute(
                db,
                user,
                "view_cart",
                {}
            )

            if not cart["items"]:

                if remove_one:
                    return {
                    "type": "clarification",
                    "message": (
                    "Your cart is empty. "
                    "Would you like some food recommendations?"
                )
                }

                return {
                    "type": "clarification",
                    "message": (
                    "Which dish would you like to order "
                    "and in what quantity?"
        )
    }

            if len(cart["items"]) > 1:
                return {
                    "message": "Which item would you like to modify?"
                }

            item = cart["items"][0]

            if remove_one:

                quantity = item["quantity"] - 1

            else:

                value = match.group(1)

                quantity = (
                    int(value)
                    if value.isdigit()
                    else NUMBERS[value]
                )

            if not 0 <= quantity <= 100:
                return {
                    "message": "Quantity must be between 0 and 100."
                }

            return execute(
                db,
                user,
                "update_cart",
                {
                    "dish_id": item["dish_id"],
                    "quantity": quantity,
                    "request_budget": budget
                }
            )

        # =====================================
        # 6. Unrecognized cart command
        # =====================================

        return None

    except HTTPException as e:

        db.rollback()

        return {
            "message": e.detail
        }