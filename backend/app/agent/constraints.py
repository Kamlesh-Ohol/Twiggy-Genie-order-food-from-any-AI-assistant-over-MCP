from .dish_parser import extract_dish, extract_quantity
import re
def extract_avoid(text):
    text = text.lower()

    aliases = {
        "peanuts": "peanut",
        "groundnut": "peanut",
        "groundnuts": "peanut",
        "moongfali": "peanut",
        "eggs": "egg",
        "milk": "dairy",
        "soya": "soy",
        "tree nuts": "tree nuts",
        "tree nut": "tree nuts",
        "gluten": "gluten",
        "shellfish": "shellfish"
    }

    names = aliases.keys() | set(aliases.values())

    item = r"\b(?:" + "|".join(sorted(names)) + r")\b"

    prefix = r"\b(?:no|without|avoid|allergic to|free of|bina)\s+"

    sep = r"(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or|aur)\s+)"

    groups = re.findall(
        prefix + item + "(?:" + sep + item + ")*",
        text
    )

    hits = [
        a
        for group in groups
        for a in re.findall(item, group)
    ]

    hits += re.findall(
        "(" + item + r")[- ]free\b",
        text
    )

    return sorted({aliases.get(a, a) for a in hits})

def extract_constraints(message):
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", message.lower())
    result = {}

    # Budget extraction
    money = re.search(
        r"\b(under|below|within|up to|max|budget of)\s*"
        r"(?:₹|rs\.?)?\s*(\d+)\b(?!\s*(?:min|hour|hr))", t
    )

    if money:
        strict = money[1] in ("under", "below")
        result["limit"] = int(money[2]) - int(strict)

    # Delivery time extraction
    time = re.search(
        r"\b(?:(under|below)\s+)?(\d+)\s*min(?:ute)?s?\b", t
    )

    if time:
        result["eta"] = int(time[2]) - int(bool(time[1]))

    # Spice level extraction
    if re.search(
        r"\b(mild|not spicy|kam spicy|non[- ]?spicy)\b", t
    ):
        result.update(spice=0, max_spice=1)

    elif re.search(r"\b(spicy|teekha|tikha)\b", t):
        result.update(spice=4, max_spice=5)

    # Dietary preference
    if re.search(r"\bjain\b", t):
        result["diet"] = "jain"

    elif re.search(r"\bnon[- ]?veg(?:etarian)?\b", t):
        result["diet"] = "nonveg"

    elif re.search(r"\b(veg|vegetarian|shakahari)\b", t):
        result["diet"] = "veg"

    # Multiple allergen extraction
    allergens = extract_avoid(t)

    if allergens:
        result["avoid"] = allergens

    if t.strip(" .!?") in {"alternatives","show alternatives","another dish","suggest alternatives"}:
        result["alternatives"] = True

    # Strip the restaurant before looking for a dish in its name.
    source = re.search(r"\bfrom\s+([a-z0-9 &'-]+?)(?=,|$|\s+(?:under|within|for|below|without|no)\b)",t)
    if source:
        result["restaurant"] = source[1].strip()
        t = t[:source.start()] + t[source.end():]

    cuisine = re.search(r"\b(north indian|south indian|street food|chinese|seafood|healthy|italian|thai|mexican|japanese)\b",t)
    if cuisine:
        result["cuisine"] = cuisine[1].title()

    category = re.search(r"\b(desserts?|sweets?|light)\b",t)
    if category:
        result["category"] = "light" if category[1]=="light" else "dessert"

    dish = extract_dish(t)
    if dish and not re.search(r"\b(no|without|avoid|allergic to)\s+"+re.escape(dish)+r"\b", t):
        result["dish"] = dish
        qty = extract_quantity(t)
        result["quantity"] = 1 if qty is None else qty
    return result
