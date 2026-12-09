"""All money is computed here, in plain Python. The language model never calculates anything."""

def line_price(menu_item, size, quantity):
    return menu_item["sizes"][size] * quantity

def compute_totals(restaurant, items, zone):
    """items: list of dicts(product_id,size,quantity). Returns subtotal, discount, delivery_charge, total and lines."""
    menu = {m["id"]: m for m in restaurant["menu"]}
    lines, subtotal, discount = [], 0, 0
    for it in items:
        m = menu[it["product_id"]]
        price = line_price(m, it["size"], it["quantity"])
        subtotal += price
        # percent promotion on one size of pizza (e.g. -10% on large pizzas)
        for promo in restaurant["promotions"]:
            if promo["type"] == "percent_off_size" and it["size"] == promo["size"] and m["category"] == "pizza":
                discount += price * promo["percent"] // 100
        lines.append(dict(product_id=it["product_id"], name=m["name"], size=it["size"], quantity=it["quantity"], price=price))
    after_discount = subtotal - discount
    delivery = None
    if zone is not None:
        delivery = next(z["charge"] for z in restaurant["delivery_zones"] if z["zone"] == zone)
        for promo in restaurant["promotions"]:
            if promo["type"] == "free_delivery_above" and after_discount >= promo["threshold"]:
                delivery = 0
    total = after_discount + (delivery or 0)
    return dict(lines=lines, subtotal=subtotal, discount=discount, delivery_charge=delivery, total=total)
