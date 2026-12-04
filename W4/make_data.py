import csv
import random
from datetime import date


random.seed(42)


header = ["order_id", "date", "customer", "product", "qty", "unit_price", "status"]
customers = [
    "أحمد محمود",
    "منى سعيد",
    "خالد علي",
    "John Smith",
    "Emily Davis",
    "Michael Brown",
]
products = ["Apple", "Banana", "Orange", "Laptop", "Headphones", "Notebook"]

rows = []
for index in range(1, 31):
    order_id = f"O{index:03d}"
    day = random.randint(1, 7)
    customer = random.choice(customers)
    product = random.choice(products)
    qty = random.randint(1, 8)
    unit_price = f"{random.choice([12, 18, 25, 40, 75, 120])}.{random.randint(0, 99):02d}"
    status = "refunded" if random.random() < 0.20 else "paid"

    if index <= 4:
        day = 1
        status = "paid"
    elif index in (5, 6):
        day = 4 if index == 5 else day
        status = "paid"
    elif 8 <= index <= 10:
        day = 2
        status = "refunded"
    elif index == 11:
        day = 3
        customer = "John Smith"
        product = "Apple"
        qty = 5
        status = "paid"
    elif index == 12:
        day = 3
        customer = "Emily Davis"
        product = "Banana"
        qty = 5
        status = "paid"
    elif index == 7:
        day = 1
        customer = "أحمد محمود"
        status = "paid"
        
    if day == 3 and index not in (11, 12):
        day = 7
        
    if index == 5:
        unit_price = "abc"
    if index == 6:
        day = 30
    if day == 2:
        status = "refunded"

    if index == 6:
        date_text = "30/11/2026"
    else:
        date_text = date(2026, 11, day).isoformat()

    rows.append(
        {
            "order_id": order_id,
            "date": date_text,
            "customer": customer,
            "product": product,
            "qty": qty,
            "unit_price": unit_price,
            "status": status,
        }
    )

with open("orders.csv", "w", encoding="utf-8", newline="") as csv_file:
    writer = csv.DictWriter(csv_file, fieldnames=header)
    writer.writeheader()
    writer.writerows(rows)
