from fastapi import HTTPException
from ..services.tools import execute
from ..services.guardrails import normalize


def validate_cart_constraints(db, user, memory):

    constraints = memory.constraints

    cart = execute(db, user, "view_cart", {})

    # Check empty cart
    if not cart["items"]:
        raise HTTPException(400, "Cart is empty")

    # Check budget
    budget = min(
        user.budget,
        constraints.get("limit", user.budget)
    )

    if cart["total"] > budget:
        raise HTTPException(
            400,
            f"Cart total ₹{cart['total']} exceeds your "
            f"current budget of ₹{budget}."
        )

    # Retrieve current menu
    menu = execute(
        db,
        user,
        "get_menu",
        {"restaurant_id": cart["restaurant_id"]}
    )

    # Create dish lookup dictionary
    dishes = {
        dish["id"]: dish
        for dish in menu["dishes"]
    }

    # Combine profile and conversation allergens
    avoid = {
        normalize(a)
        for a in list(user.allergens or [])
        + constraints.get("avoid", [])
    }

    diet = constraints.get("diet")

    for item in cart["items"]:

        dish = dishes.get(item["dish_id"])

        # Check availability and profile restrictions
        if dish is None:
            raise HTTPException(
                400,
                f"{item['name']} is unavailable or conflicts "
                "with your profile restrictions."
            )

        name = dish["name"]

        # Validate vegetarian preference
        if diet in ("veg", "jain") and dish["veg_type"] != "veg":
            raise HTTPException(
                400,
                f"{name} conflicts with your vegetarian preference."
            )

        # Validate Jain preference
        if diet == "jain" and not dish["jain_friendly"]:
            raise HTTPException(
                400,
                f"{name} is not Jain-friendly."
            )

        # Validate non-vegetarian request
        if diet == "nonveg" and dish["veg_type"] != "nonveg":
            raise HTTPException(
                400,
                f"{name} does not match your non-veg request."
            )

        # Validate allergen information
        if dish.get("allergens") is None:
            raise HTTPException(
                400,
                f"Allergen information unavailable for {name}."
            )

        allergens = {
            normalize(a) for a in dish["allergens"]
        }

        conflicts = avoid & allergens

        if conflicts:
            raise HTTPException(
                400,
                f"{name} contains excluded allergens: "
                f"{', '.join(sorted(conflicts))}."
            )

        # Validate delivery time
        if dish["eta_minutes"] > constraints.get("eta", float("inf")):
            raise HTTPException(
                400,
                f"{name} exceeds your delivery time limit."
            )

        # Validate minimum spice
        if dish["spice_level"] < constraints.get("spice", 0):
            raise HTTPException(
                400,
                f"{name} is below your preferred spice level."
            )

        # Validate maximum spice
        if dish["spice_level"] > constraints.get("max_spice", 5):
            raise HTTPException(
                400,
                f"{name} exceeds your preferred spice level."
            )

    return cart