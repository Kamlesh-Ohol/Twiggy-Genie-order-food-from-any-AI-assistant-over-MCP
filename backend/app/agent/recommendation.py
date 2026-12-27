from .constraints import extract_constraints
from ..services.tools import execute
from ..services.guardrails import normalize

def recommend(db, user, message, memory=None):

    if memory is not None:
        constraints = memory.update_constraints(message)
    else:
        constraints = extract_constraints(message)

    # Respect both profile and requested budget
    budget = min(
        user.budget,
        constraints.get("limit", user.budget)
    )




# Dish and quantity preferences
    requested_dish = constraints.get("dish")

    quantity = constraints.get("quantity", 1)

    if not 1 <= quantity <= 100:
        return []

# Calculate maximum affordable unit price
    unit_budget = budget // quantity

    if unit_budget <= 0:
        return []

















    if budget <= 0 or constraints.get("eta", 1) <= 0:
        return []

    # Prepare search parameters
    filters = {
        "max_price": unit_budget,
        "max_eta": constraints.get("eta"),
        "min_spice": constraints.get("spice"),
        "veg_only": constraints.get("diet") in ("veg", "jain")
    }

    # Search restaurants
    restaurants = execute(
        db,
        user,
        "search_restaurants",
        filters
    )

    # Combine profile and requested allergens
    avoid = {
        normalize(a)
        for a in list(user.allergens or [])
        + constraints.get("avoid", [])
    }

    recommendations = []

    for restaurant in restaurants:

        menu = execute(
            db,
            user,
            "get_menu",
            {"restaurant_id": restaurant["id"]}
        )

        for dish in menu["dishes"]:


          # Match requested dish name
            if requested_dish:

                actual_name = dish["name"].lower()

                if requested_dish not in actual_name:
                    continue

            # Validate total cost for requested quantity
            if dish["price"] * quantity > budget:
                continue










            # Budget validation
            if dish["price"] > budget:
                continue

            # Delivery time validation
            if dish["eta_minutes"] > constraints.get("eta", float("inf")):
                continue

            # Minimum spice validation
            if dish["spice_level"] < constraints.get("spice", 0):
                continue

            # Maximum spice validation
            if dish["spice_level"] > constraints.get("max_spice", 5):
                continue

            # Dietary validation
            diet = constraints.get("diet")

            if diet in ("veg", "jain") and dish["veg_type"] != "veg":
                continue

            if diet == "jain" and not dish["jain_friendly"]:
                continue

            if diet == "nonveg" and dish["veg_type"] != "nonveg":
                continue

            # Allergen validation
            if dish.get("allergens") is None:
                continue

            dish_allergens = {
                normalize(a) for a in dish["allergens"]
            }

            if avoid & dish_allergens:
                continue

            # Store matching dishes
            recommendations.append({
                "dish_id": dish["id"],
                "name": dish["name"],
                "restaurant": restaurant["name"],
                "restaurant_id": restaurant["id"],
                "price": dish["price"],
                "quantity":     quantity,
                "total_price": dish["price"] * quantity,
                "eta": dish["eta_minutes"],
                "rating": dish["rating"],
                "spice": dish["spice_level"]
            })

    # Rank recommendations
    recommendations.sort(
        key=lambda d: (-d["rating"], d["eta"], d["price"])
    )

    results = recommendations[:5]

    if memory is not None:
        memory.save_recommendations(results)

    return results