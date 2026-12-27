# import re
# from .cart_actions import handle_cart, POSITIONS


# def handle_clarification(db, user, message, memory):

#     text = message.lower().strip().rstrip(".!?")

#     # Handle pending clarification
#     if memory.pending_action == "add_item":

#         if text in ["cancel", "never mind", "forget it", "no"]:

#             memory.clear_pending_action()

#             return {
#                 "type": "clarification_cancelled",
#                 "message": "No item was added."
#             }

#         match = re.fullmatch(
#             r"(?:the )?(first|second|third|fourth|fifth|\d+)"
#             r"(?: one)?",
#             text
#         )

#         if match:

#             value = match.group(1)

#             position = (
#                 int(value) if value.isdigit()
#                 else POSITIONS[value]
#             )

#             if not 1 <= position <= len(memory.pending_options):

#                 return {
#                     "type": "clarification",
#                     "message": (
#                         f"Please select a dish between "
#                         f"1 and {len(memory.pending_options)}."
#                     ),
#                     "options": memory.pending_options.copy()
#                 }

#             dish = memory.pending_options[position - 1]

#             # Ensure recommendations have not changed
#             current = memory.get_recommendation(position)

#             if not current or current["dish_id"] != dish["dish_id"]:

#                 memory.clear_pending_action()

#                 return {
#                     "type": "clarification",
#                     "message": "Recommendations changed. Please select again."
#                 }

#             memory.clear_pending_action()

#             result = handle_cart(
#                 db,
#                 user,
#                 f"add the {position} one",
#                 memory
#             )

#             if result is None:
#                 return {
#                     "type": "error",
#                     "message": "Unable to process the selection."
#                 }

#             if "message" in result:
#                 return {
#                     "type": "cart_feedback",
#                     "message": result["message"]
#                 }

#             return {
#                 "type": "cart",
#                 "message": (
#                     f"{dish['name']} added to your cart. "
#                     f"Total: ₹{result['total']}"
#                 ),
#                 "cart": result
#             }

#         # A new instruction replaces the pending selection
#         memory.clear_pending_action()

#     # Detect ambiguous add requests
#     if text in [
#         "add it",
#         "add that",
#         "add this",
#         "add one",
#         "add to cart",
#         "add that one"
#     ]:

#         if not memory.recommendations:

#             return {
#                 "type": "clarification",
#                 "message": "What would you like to add to your cart?"
#             }

#         memory.clear_confirmation()

# # Automatically select the only available recommendation
#         if len(memory.recommendations) == 1:

#             dish = memory.recommendations[0]

#         memory.clear_pending_action()

#         result = handle_cart(
#         db,
#         user,
#         "add the first one",
#         memory
#         )

#         if result is None:
#             return {
#             "type": "error",
#             "message": "Unable to add the selected dish."
#         }

#         if "message" in result:
#             return {
#             "type": "cart_feedback",
#             "message": result["message"]
#         }

#         return {
#         "type": "cart",
#         "message": (
#             f"{dish['name']} added to your cart. "
#             f"Total: ₹{result['total']}"
#         ),
#         "cart": result
#         }

# # Multiple recommendations require clarification
#         memory.pending_action = "add_item"
#         memory.pending_options = memory.recommendations.copy()

#     return {
#             "type": "clarification",
#             "message": "Which dish would you like to add?",
#             "options": memory.pending_options.copy()
#         }

#     return None

import re
from .cart_actions import handle_cart, POSITIONS


def handle_clarification(db, user, message, memory):

    text = message.lower().strip().rstrip(".!?")

    # Handle pending clarification
    if memory.pending_action == "add_item":

        if text in ["cancel", "never mind", "forget it", "no"]:

            memory.clear_pending_action()

            return {
                "type": "clarification_cancelled",
                "message": "No item was added."
            }

        match = re.fullmatch(
            r"(?:the )?(first|second|third|fourth|fifth|\d+)"
            r"(?: one)?",
            text
        )

        if match:

            value = match.group(1)

            position = (
                int(value) if value.isdigit()
                else POSITIONS[value]
            )

            if not 1 <= position <= len(memory.pending_options):

                return {
                    "type": "clarification",
                    "message": (
                        f"Please select a dish between "
                        f"1 and {len(memory.pending_options)}."
                    ),
                    "options": memory.pending_options.copy()
                }

            dish = memory.pending_options[position - 1]

            # Ensure recommendations have not changed
            current = memory.get_recommendation(position)

            if not current or current["dish_id"] != dish["dish_id"]:

                memory.clear_pending_action()

                return {
                    "type": "clarification",
                    "message": "Recommendations changed. Please select again."
                }

            memory.clear_pending_action()

            result = handle_cart(
                db,
                user,
                f"add the {position} one",
                memory
            )

            if result is None:
                return {
                    "type": "error",
                    "message": "Unable to process the selection."
                }

            if "message" in result:
                return {
                    "type": "cart_feedback",
                    "message": result["message"]
                }

            return {
                "type": "cart",
                "message": (
                    f"{dish['name']} added to your cart. "
                    f"Total: ₹{result['total']}"
                ),
                "cart": result
            }

        # A new instruction replaces the pending selection
        memory.clear_pending_action()

    # Detect ambiguous add requests
    if text in [
        "add it",
        "add that",
        "add this",
        "add one",
        "add to cart",
        "add that one"
    ]:

        if not memory.recommendations:

            return {
                "type": "clarification",
                "message": "What would you like to add to your cart?"
            }

        memory.clear_confirmation()

        # Automatically select the only available recommendation
        if len(memory.recommendations) == 1:

            dish = memory.recommendations[0]

            memory.clear_pending_action()

            result = handle_cart(
                db,
                user,
                "add the first one",
                memory
            )

            if result is None:
                return {
                    "type": "error",
                    "message": "Unable to add the selected dish."
                }

            if "message" in result:
                return {
                    "type": "cart_feedback",
                    "message": result["message"]
                }

            return {
                "type": "cart",
                "message": (
                    f"{dish['name']} added to your cart. "
                    f"Total: ₹{result['total']}"
                ),
                "cart": result
            }

        # Multiple recommendations require clarification
        memory.pending_action = "add_item"
        memory.pending_options = memory.recommendations.copy()

        return {
            "type": "clarification",
            "message": "Which dish would you like to add?",
            "options": memory.pending_options.copy()
        }

    return None