from types import SimpleNamespace as S
import pytest
from app.services.guardrails import validate_dish, validate_total, GuardrailError

def test_allergen():
    with pytest.raises(GuardrailError):
        validate_dish(S(diet='veg',allergens=['peanuts']),S(veg_type='veg',jain_friendly=True,allergens=['peanut']))
def test_jain():
    with pytest.raises(GuardrailError):
        validate_dish(S(diet='jain',allergens=[]),S(veg_type='veg',jain_friendly=False,allergens=[]))
def test_egg():
    with pytest.raises(GuardrailError):
        validate_dish(S(diet='veg',allergens=[]),S(veg_type='egg',jain_friendly=True,allergens=[]))
def test_budget():
    with pytest.raises(GuardrailError): validate_total(S(budget=500),301,300)
