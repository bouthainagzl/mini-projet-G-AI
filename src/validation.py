"""Pydantic schema of the order ticket + checks against the restaurant menu."""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, ValidationError

class Item(BaseModel):
    product_id: str
    size: str
    quantity: int = Field(ge=1, le=20)
    removed_ingredients: List[str] = []

class Customer(BaseModel):
    zone: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = Field(default=None, pattern=r"^0[567]\d{8}$")   # Algerian mobile number

class Ticket(BaseModel):
    restaurant_id: str
    items: List[Item]
    customer: Customer
    status: Literal["incomplete", "awaiting_confirmation", "confirmed", "cancelled"]
    subtotal: int
    discount: int
    delivery_charge: Optional[int]
    total: int

def check_against_menu(restaurant, ticket):
    """Return a list of problems: unknown product, size not sold, ingredient not in the recipe."""
    menu = {m["id"]: m for m in restaurant["menu"]}
    problems = []
    for it in ticket.items:
        m = menu.get(it.product_id)
        if m is None: problems.append(f"unknown product {it.product_id}"); continue
        if it.size not in m["sizes"]: problems.append(f"size {it.size} not sold for {m['name']}")
        for ing in it.removed_ingredients:
            if ing not in m["ingredients"]: problems.append(f"{ing} is not an ingredient of {m['name']}")
    return problems

def validate_ticket(restaurant, data):
    """Validate a ticket dict. Returns (Ticket or None, list of error strings)."""
    try:
        t = Ticket(**data)
    except ValidationError as e:
        return None, [str(x["loc"]) + ": " + x["msg"] for x in e.errors()]
    errs = check_against_menu(restaurant, t)
    return (None if errs else t), errs
