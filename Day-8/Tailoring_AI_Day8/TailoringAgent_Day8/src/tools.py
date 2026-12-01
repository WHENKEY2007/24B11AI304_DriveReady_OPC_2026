import csv, os
from langchain_groq import ChatGroq
from langchain.tools import tool
from dotenv import load_dotenv

load_dotenv()
if not os.getenv("GROQ_API_KEY") or os.getenv("GROQ_API_KEY") == "add_your_groq_api_key_here":
    raise RuntimeError("Add your real GROQ_API_KEY to .env before running.")

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3)

# Replace placeholders with your real prices. Do not guess or invent prices.
SERVICES = {
    "blouse stitching": None,
    "kurti stitching": None,
    "churidar stitching": None,
    "pant alteration": None,
    "blouse alteration": None,
    "fall and pico": None,
}
HOURS = {day: "Please confirm with the owner" for day in
         ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]}
FAQS = {
    "measurements": "Please contact the shop to confirm required measurements.",
    "fitting": "Please contact the shop to confirm fitting and trial arrangements.",
    "delivery": "Please confirm delivery availability and charges with the owner.",
    "payment": "Please confirm payment methods and advance requirements with the owner.",
    "alteration": "Please share garment and alteration details so the shop can confirm feasibility.",
    "urgent": "Urgent delivery depends on workload. The owner must confirm the date.",
    "cancellation": "Please confirm the cancellation policy with the owner.",
}

@tool
def get_price(service: str, quantity: int = 1) -> str:
    """Look up a configured tailoring price; never estimate a missing price."""
    if quantity < 1:
        return "Quantity must be at least one."
    price = SERVICES.get(service.lower().strip())
    if price is None:
        return f"No confirmed price for {service}. Please ask the owner to confirm."
    return f"{quantity} x {service} = Rs {price * quantity}"

@tool
def is_open(day: str) -> str:
    """Check the configured opening-hours information for a weekday."""
    hours = HOURS.get(day.lower().strip())
    return f"{day}: {hours}." if hours else f"{day} is not a weekday name."

@tool
def search_faq(question: str) -> str:
    """Find tailoring information about measurements, fitting, delivery, payment and policies."""
    q = question.lower()
    found = [answer for key, answer in FAQS.items() if key in q]
    return "\n".join(found) if found else "No confirmed answer found. Please ask the owner."

def save_order(order: dict, path: str = "data/orders.csv"):
    """Save an owner-approved tailoring order to CSV."""
    os.makedirs("data", exist_ok=True)
    fields = ["customer_name", "phone", "garment", "service", "quantity",
              "delivery_date", "measurements", "instructions", "estimated_total"]
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            writer.writeheader()
        writer.writerow({key: order.get(key, "") for key in fields})
