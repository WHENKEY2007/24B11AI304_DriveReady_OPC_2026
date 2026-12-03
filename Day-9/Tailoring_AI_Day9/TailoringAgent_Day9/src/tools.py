import csv, logging, os, smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
log = logging.getLogger("team")
key = os.getenv("GROQ_API_KEY")
if not key or key.startswith("put_your_"):
    raise RuntimeError("Add GROQ_API_KEY to .env.")
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3)

# Replace None values with your actual tailoring prices.
SERVICES = {
    "blouse stitching": None,
    "kurti stitching": None,
    "churidar stitching": None,
    "pant alteration": None,
    "blouse alteration": None,
    "fall and pico": None,
}
HOURS = {d: "Please confirm with the owner" for d in
         ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]}
FAQS = {
    "measurements": "Please contact the shop to confirm required measurements.",
    "fitting": "Please contact the shop to confirm fitting arrangements.",
    "delivery": "Delivery dates depend on workload and must be confirmed by the owner.",
    "payment": "Please confirm payment methods and advance requirements with the owner.",
    "alteration": "Please share the garment and alteration details so the shop can confirm feasibility.",
}

def format_menu():
    lines = ["🧵 Tailoring Services & Price List"]
    for service, price in SERVICES.items():
        amount = f"₹{price:.2f}" if isinstance(price, (int, float)) else "Price to be confirmed"
        lines.append(f"• {service.title()} — {amount}")
    lines.append("\nMessage us to confirm availability and final pricing.")
    return "\n".join(lines)

@tool
def get_price(service: str, quantity: int = 1) -> str:
    """Look up a configured tailoring service price; never estimate missing prices."""
    if quantity < 1: return "Quantity must be at least one."
    price = SERVICES.get(service.lower().strip())
    return f"{quantity} x {service} = ₹{price*quantity:.2f}" if price is not None else f"No confirmed price for {service}. Please ask the owner."

@tool
def is_open(day: str) -> str:
    """Check configured opening hours for a weekday."""
    hours = HOURS.get(day.lower().strip())
    return f"{day}: {hours}" if hours else f"{day} is not a weekday name."

@tool
def search_faq(question: str) -> str:
    """Find tailoring information about measurements, fitting, delivery, payment and alterations."""
    q = question.lower()
    answers = [v for k,v in FAQS.items() if k in q]
    return "\n".join(answers) if answers else "I don't have a confirmed answer. Please ask the owner."

def _csv_backup(order):
    path = BASE_DIR / "data" / "orders.csv"; path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["customer_name","phone","garment","service","quantity","delivery_date",
              "measurements","instructions","estimated_total","status","created_at"]
    new = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new: w.writeheader()
        row = {k: (order.get(k) if order.get(k) is not None else "") for k in fields}
        row["status"] = "Owner approved - Google Sheets unavailable"
        row["created_at"] = datetime.now().isoformat(timespec="seconds")
        w.writerow(row)
    return str(path)

def save_order(order):
    """Write approved order to Google Sheets, falling back to CSV if unavailable."""
    values = [order.get(k) if order.get(k) is not None else "" for k in ["customer_name","phone","garment","service","quantity",
              "delivery_date","measurements","instructions","estimated_total"]]
    values += ["Owner approved", datetime.now().isoformat(timespec="seconds")]
    headers = ["customer_name","phone","garment","service","quantity","delivery_date",
               "measurements","instructions","estimated_total","status","created_at"]
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        cred_file = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
        cred_path = Path(cred_file)
        if not cred_path.exists() and (BASE_DIR / cred_file).exists():
            cred_path = BASE_DIR / cred_file
        if not cred_path.exists(): raise FileNotFoundError(f"Missing {cred_file}")
        creds = Credentials.from_service_account_file(str(cred_path), scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ])
        client = gspread.authorize(creds)
        sheet_id = (os.getenv("GOOGLE_SHEET_ID") or "").strip()
        sh = client.open_by_key(sheet_id) if sheet_id else client.open(os.getenv("GOOGLE_SHEET_NAME", "Tailoring Orders"))
        try: ws = sh.worksheet("orders")
        except gspread.WorksheetNotFound:
            ws = sh.add_worksheet(title="orders", rows=1000, cols=len(headers))
            ws.append_row(headers)
        ws.append_row(values)
        log.info("operations: order saved to Google Sheets")
        return "Google Sheets"
    except Exception as exc:
        backup = _csv_backup(order)
        log.exception("Google Sheets save failed; order backed up to %s", backup)
        return f"CSV backup ({backup}); Sheets error: {type(exc).__name__}"

def send_email(to: str, subject: str, body: str) -> str:
    """Send an invoice copy via Gmail App Password; never fail an approved order."""
    sender = (os.getenv("GMAIL_ADDRESS") or "").strip()
    app_pw = (os.getenv("GMAIL_APP_PASSWORD") or "").strip()
    recipient = (to or "").strip()
    if not sender or not app_pw or not recipient:
        log.info("gmail: skipped (GMAIL_ADDRESS, GMAIL_APP_PASSWORD or recipient not set)")
        return "Skipped (Gmail not configured)"
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, app_pw)
            server.send_message(msg)
        log.info("gmail: sent '%s' to %s", subject, recipient)
        return f"Sent to {recipient}"
    except Exception as exc:
        log.exception("gmail: failed to send '%s'", subject)
        return f"Email failed ({type(exc).__name__})"
