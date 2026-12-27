import re


NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10
}


DISH_PATTERNS = [
    "hyderabadi chicken biryani",
    "chicken biryani",
    "paneer biryani",
    "mutton biryani",
    "egg biryani",
    "veg dum biryani",
    "egg fried rice",
    "chicken fried rice",
    "veg fried rice",
    "prawn curry",
    "butter chicken",
    "chilli paneer",
    "kadai paneer",
    "paneer tikka",
    "mysore masala dosa",
    "masala dosa",
    "pav bhaji",
    "vada pav",
    "medu vada",
    "idli sambar",
    "biryani",
    "fried rice",
    "dosa",
    "paneer",
    "chicken"
]


def extract_dish(message):

    text = message.lower().strip()

    text = re.sub(
        r"\bbiryanis\b",
        "biryani",
        text
    )

    text = re.sub(
        r"\bdosas\b",
        "dosa",
        text
    )

    for dish in DISH_PATTERNS:

        if re.search(
            rf"\b{re.escape(dish)}\b",
            text
        ):
            return dish

    return None


def extract_quantity(message):

    text = message.lower().strip()

    number_pattern = (
        r"\d+|one|two|three|four|five|six|"
        r"seven|eight|nine|ten"
    )

    patterns = [
        rf"\bfor\s+({number_pattern})\b",
        rf"\b({number_pattern})\s+(?:plates?|portions?|servings?)\b",
        rf"^(?:order |get me |i want )?({number_pattern})\s+(?!minutes?\b|min\b|rupees?\b|rs\b)[a-z]"
    ]

    for pattern in patterns:

        match = re.search(pattern, text)

        if match:

            value = match.group(1)

            if value.isdigit():
                return int(value)

            return NUMBER_WORDS[value]

    return None