import csv
from pathlib import Path
from src.models import TailoringOrder

ORDERS_FILE = Path("data/orders.csv")
FIELDS = [
    "customer_name", "phone", "garment_type", "service", "quantity",
    "delivery_date", "measurements", "special_instructions",
]

def save_order(order: TailoringOrder) -> str:
    """Append an approved order to the local CSV file."""
    ORDERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    exists = ORDERS_FILE.exists() and ORDERS_FILE.stat().st_size > 0
    with ORDERS_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow(order.model_dump())
    return str(ORDERS_FILE)
