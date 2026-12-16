import csv
import random
from pathlib import Path

random.seed(42)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "input"
DATA.mkdir(parents=True, exist_ok=True)

STORE_COUNT = 300
PRODUCT_COUNT = 100

categories = [
    "Produce",
    "Dairy",
    "Bakery",
    "Meat",
    "Frozen",
    "Beverages",
    "Seafood",
    "Pantry",
    "Household",
    "Personal Care"
]

products = [
    "Bananas", "Whole Milk", "Bread",
    "Chicken Breast", "Frozen Peas",
    "Orange Juice", "Salmon",
    "Rice", "Paper Towels", "Shampoo"
]

rows = []

for store in range(1, STORE_COUNT + 1):
    for product in range(1, PRODUCT_COUNT + 1):

        index = (product - 1) % len(products)
        price = random.randint(199, 2999)
        promo = round(price * 0.85)

        rows.append([
            f"STR{store:03d}",
            f"SKU{product:05d}",
            f"{products[index]} - Variant {(product - 1) // 10 + 1}",
            categories[index],
            f"{price / 100:.2f}",
            f"{promo / 100:.2f}",
            "CAD"
        ])

headers = [
    "store_id",
    "sku",
    "product_name",
    "category",
    "regular_price",
    "promotional_price",
    "currency"
]


def write_csv(filename, records):
    with open(DATA / filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(records)


write_csv("pricing_valid.csv", rows)

# INC-001: Duplicate store and SKU with conflicting prices.
corrupted_rows = rows.copy()
duplicate = rows[100].copy()
duplicate[5] = "0.01"
corrupted_rows.append(duplicate)

write_csv("pricing_incident_001.csv", corrupted_rows)

print("Retail data generation completed")
print(f"Stores: {STORE_COUNT}")
print(f"Products: {PRODUCT_COUNT}")
print(f"Valid pricing records: {len(rows)}")
print(f"Incident pricing records: {len(corrupted_rows)}")
print("Injected conflicting duplicate price: STR002 / SKU00001")