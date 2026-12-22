class GuardrailError(ValueError):
    pass


def normalize(s):
    s = s.strip().lower().replace(' ', '_').replace('-', '_')
    aliases = {'peanuts': 'peanut', 'groundnut': 'peanut', 'groundnuts': 'peanut',
               'tree_nuts': 'tree_nut', 'eggs': 'egg', 'milk': 'dairy',
               'shellfishes': 'shellfish', 'soya': 'soy'}
    return aliases.get(s, s)


def validate_dish(user, dish):
    allowed = {'veg': {'veg'}, 'jain': {'veg'}, 'eggetarian': {'veg', 'egg'},
               'nonveg': {'veg', 'egg', 'nonveg'}}
    if dish.veg_type not in allowed.get(user.diet, set()):
        raise GuardrailError('Diet restriction')
    if user.diet == 'jain' and not dish.jain_friendly:
        raise GuardrailError('Not Jain-friendly')
    if dish.allergens is None:
        raise GuardrailError('Unknown allergen metadata')
    conflicts = {normalize(a) for a in user.allergens} & {normalize(a) for a in dish.allergens}
    if conflicts:
        raise GuardrailError('Allergen conflict: ' + ', '.join(sorted(conflicts)))


def validate_total(user, total, request_budget=None):
    limit = min(user.budget, request_budget) if request_budget is not None else user.budget
    if total > limit:
        raise GuardrailError('Budget exceeded')
