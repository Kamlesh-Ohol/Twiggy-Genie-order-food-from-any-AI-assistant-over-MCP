from pydantic import BaseModel, Field
from typing import Literal
Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
class Profile(BaseModel):
    diet: Diet
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1)
    budget: int = Field(default=500, gt=0)
    address: str = ""
class Register(Profile):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)
class Login(BaseModel):
    email: str
    password: str
class CartAdd(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=100)
