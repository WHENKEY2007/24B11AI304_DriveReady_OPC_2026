import csv
from pathlib import Path

path = Path("data/orders.csv")
if not path.exists():
    print("No orders file yet. Run python main.py first.")
else:
    with path.open("r", newline="", encoding="utf-8") as f:
        count = max(sum(1 for _ in csv.reader(f)) - 1, 0)
    print(f"Saved order rows (excluding header): {count}")
