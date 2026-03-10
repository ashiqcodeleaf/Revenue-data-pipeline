"""
generate_dataset.py
-------------------
Generates a realistic synthetic e-commerce dataset (~50K rows) matching the
Kaggle "E-Commerce Data" schema.

Columns: InvoiceNo, StockCode, Description, Quantity, InvoiceDate,
         UnitPrice, CustomerID, Country

Usage:
    python scripts/generate_dataset.py
"""

import os
import random
import string
import csv
from datetime import datetime, timedelta

# ── Configuration ─────────────────────────────────────────────────────────────
NUM_ROWS = 50000
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "ecommerce_data.csv")

# Seed for reproducibility
random.seed(42)

# ── Reference data ────────────────────────────────────────────────────────────
COUNTRIES = [
    ("United Kingdom", 0.82),
    ("France", 0.03),
    ("Germany", 0.03),
    ("Spain", 0.02),
    ("Netherlands", 0.02),
    ("Belgium", 0.01),
    ("Switzerland", 0.01),
    ("Portugal", 0.01),
    ("Australia", 0.01),
    ("Norway", 0.005),
    ("Italy", 0.005),
    ("Channel Islands", 0.005),
    ("Finland", 0.003),
    ("Cyprus", 0.002),
    ("Sweden", 0.005),
    ("Austria", 0.003),
    ("Denmark", 0.003),
    ("Japan", 0.002),
    ("Poland", 0.002),
    ("Israel", 0.002),
    ("USA", 0.005),
    ("Singapore", 0.002),
    ("Canada", 0.002),
    ("Brazil", 0.001),
    ("UAE", 0.001),
]

PRODUCTS = [
    ("WHITE HANGING HEART T-LIGHT HOLDER", 2.55),
    ("WHITE METAL LANTERN", 3.39),
    ("CREAM CUPID HEARTS COAT HANGER", 2.75),
    ("KNITTED UNION FLAG HOT WATER BOTTLE", 3.39),
    ("RED WOOLLY HOTTIE WHITE HEART.", 3.39),
    ("SET 7 BABUSHKA NESTING BOXES", 7.65),
    ("GLASS STAR FROSTED T-LIGHT HOLDER", 4.25),
    ("HAND WARMER UNION JACK", 1.85),
    ("HAND WARMER RED POLKA DOT", 1.85),
    ("ASSORTED COLOUR BIRD ORNAMENT", 1.69),
    ("POPPY'S PLAYHOUSE BEDROOM", 2.10),
    ("POPPY'S PLAYHOUSE KITCHEN", 2.10),
    ("FELTCRAFT PRINCESS CHARLOTTE DOLL", 3.75),
    ("IVORY KNITTED MUG COSY", 1.65),
    ("BOX OF 6 ASSORTED COLOUR TEASPOONS", 4.25),
    ("ALARM CLOCK BAKELIKE RED", 3.75),
    ("ALARM CLOCK BAKELIKE GREEN", 3.75),
    ("ALARM CLOCK BAKELIKE PINK", 3.75),
    ("PANDA AND BUNNIES STICKER SHEET", 0.85),
    ("STARS GIFT TAPE", 0.65),
    ("INFLATABLE POLITICAL GLOBE", 0.85),
    ("VINTAGE BILLBOARD DRINK ME MUG", 1.25),
    ("VINTAGE BILLBOARD LOVE/HATE MUG", 1.25),
    ("WOOD 2 DRAWER CABINET WHITE FINISH", 4.95),
    ("WOOD S/3 CABINET ANT WHITE FINISH", 6.35),
    ("WOODEN PICTURE FRAME WHITE FINISH", 2.95),
    ("WOODEN STAR CHRISTMAS SCANDINAVIAN", 1.65),
    ("MINI PAINT SET VINTAGE", 0.65),
    ("POSTAGE", 18.00),
    ("DOTCOM POSTAGE", 15.00),
    ("RABBIT NIGHT LIGHT", 2.46),
    ("DOUGHNUT LIP GLOSS", 1.25),
    ("12 COLOURED PARTY BALLOONS", 0.21),
    ("PACK OF 60 PINK PAISLEY CAKE CASES", 0.55),
    ("NATURAL SLATE HEART CHALKBOARD", 3.29),
    ("SET OF 4 PANTRY JELLY MOULDS", 1.95),
    ("STRAWBERRY CERAMIC TRINKET BOX", 1.25),
    ("ROUND SNACK BOXES SET OF4 WOODLAND", 2.95),
    ("SPACEBOY LUNCH BOX", 1.95),
    ("DOLLY GIRL LUNCH BOX", 1.95),
    ("ROUND SNACK BOXES SET OF 4 FRUITS", 2.95),
    ("HOME BUILDING BLOCK WORD", 5.95),
    ("LOVE BUILDING BLOCK WORD", 5.95),
    ("RED RETROSPOT CHARLOTTE BAG", 0.85),
    ("CHARLOTTE BAG PINK POLKADOT", 0.85),
    ("LUNCH BAG RED RETROSPOT", 1.65),
    ("LUNCH BAG SUKI DESIGN", 1.65),
    ("LUNCH BAG WOODLAND", 1.65),
    ("LUNCH BAG BLACK SKULL.", 1.65),
    ("SET OF 3 CAKE TINS PANTRY DESIGN", 4.95),
]

COUNTRY_NAMES = [c[0] for c in COUNTRIES]
COUNTRY_WEIGHTS = [c[1] for c in COUNTRIES]
# Normalize weights
total_w = sum(COUNTRY_WEIGHTS)
COUNTRY_WEIGHTS = [w / total_w for w in COUNTRY_WEIGHTS]


def random_stock_code():
    """Generate a stock code like '85123A', '22423', '84406B'."""
    digits = "".join(random.choices(string.digits, k=5))
    if random.random() < 0.3:
        digits += random.choice(string.ascii_uppercase)
    return digits


def random_invoice_date(start: datetime, end: datetime) -> datetime:
    """Random datetime between start and end with business-hour bias."""
    delta = end - start
    rand_seconds = random.randint(0, int(delta.total_seconds()))
    dt = start + timedelta(seconds=rand_seconds)
    # Bias towards business hours (8:00 - 18:00)
    if random.random() < 0.85:
        dt = dt.replace(hour=random.randint(8, 17), minute=random.randint(0, 59))
    return dt


def generate_dataset():
    """Main generation logic."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    start_date = datetime(2010, 12, 1)
    end_date = datetime(2011, 12, 9)

    # Pre-generate stock codes mapped to products
    product_codes = {}
    for desc, price in PRODUCTS:
        product_codes[desc] = (random_stock_code(), price)

    # Customer pool (about 4,300 unique customers, some rows will have missing ID)
    customer_ids = list(range(12346, 16700))

    rows = []
    invoice_counter = 536365  # Starting invoice number like the real dataset

    i = 0
    while i < NUM_ROWS:
        # Each invoice has 1-25 line items
        num_items = random.choices(
            range(1, 26), weights=[20 - min(x, 19) for x in range(25)], k=1
        )[0]
        num_items = min(num_items, NUM_ROWS - i)

        invoice_no = str(invoice_counter)
        is_cancelled = random.random() < 0.05  # 5% cancellation rate
        if is_cancelled:
            invoice_no = "C" + invoice_no

        inv_date = random_invoice_date(start_date, end_date)
        country = random.choices(COUNTRY_NAMES, weights=COUNTRY_WEIGHTS, k=1)[0]

        # 25% of rows have missing customer ID
        if random.random() < 0.25:
            customer_id = ""
        else:
            customer_id = str(random.choice(customer_ids))

        for _ in range(num_items):
            desc, base_price = random.choice(PRODUCTS)
            stock_code = product_codes[desc][0]

            # Price variation ±20%
            unit_price = round(base_price * random.uniform(0.8, 1.2), 2)

            if is_cancelled:
                quantity = -random.randint(1, 12)
            else:
                quantity = random.randint(1, 24)

            rows.append(
                {
                    "InvoiceNo": invoice_no,
                    "StockCode": stock_code,
                    "Description": desc,
                    "Quantity": quantity,
                    "InvoiceDate": inv_date.strftime("%m/%d/%Y %H:%M"),
                    "UnitPrice": unit_price,
                    "CustomerID": customer_id,
                    "Country": country,
                }
            )
            i += 1
            if i >= NUM_ROWS:
                break

        invoice_counter += 1

    # Write CSV
    fieldnames = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country",
    ]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✓ Generated {len(rows):,} rows → {os.path.abspath(OUTPUT_FILE)}")
    return OUTPUT_FILE


if __name__ == "__main__":
    generate_dataset()
