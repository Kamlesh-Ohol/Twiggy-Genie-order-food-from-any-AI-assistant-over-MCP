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
    'hyderabadi chicken biryani',
    'grilled chicken bowl',
    'paneer butter masala',
    'schezwan fried rice',
    'chicken fried rice',
    'chicken kathi roll',
    'mysore masala dosa',
    'paneer tikka salad',
    'chettinad chicken',
    'chocolate brownie',
    'veg hakka noodles',
    'kung pao chicken',
    'chicken biryani',
    'veg dum biryani',
    'butter chicken',
    'egg fried rice',
    'millet khichdi',
    'mutton biryani',
    'paneer biryani',
    'veg fried rice',
    'veg manchurian',
    'chilli paneer',
    'chole bhature',
    'fruit custard',
    'peanut chikki',
    'sprouts chaat',
    'aloo paratha',
    'kadai paneer',
    'paneer tikka',
    'quinoa salad',
    'crab masala',
    'dal makhani',
    'egg biryani',
    'gulab jamun',
    'idli sambar',
    'masala dosa',
    'prawn curry',
    'fried rice',
    'jeera rice',
    'lemon rice',
    'rogan josh',
    'bhel puri',
    'medu vada',
    'pani puri',
    'pav bhaji',
    'rava upma',
    'veg thali',
    'fish fry',
    'rasmalai',
    'vada pav',
    'biryani',
    'chicken',
    'dabeli',
    'paneer',
    'dosa',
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
        rf"\bfor\s+({number_pattern})\b(?!\s*(?:min|rupees|rs|hours))",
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