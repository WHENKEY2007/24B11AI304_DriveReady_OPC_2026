import logging, os
from typing import Optional
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langgraph.types import interrupt
from src.tools import llm, SERVICES, get_price, is_open, search_faq, save_order, send_email

log = logging.getLogger("team")

class TailoringOrder(BaseModel):
    customer_name: str = Field(description="Customer name")
    phone: str = Field(description="Customer phone")
    garment: str = Field(description="Garment type")
    service: str = Field(description=f"Tailoring service (use one of {list(SERVICES.keys())} when it matches)")
    quantity: int = Field(ge=1)
    delivery_date: str = Field(description="Requested delivery date")
    measurements: Optional[str] = None
    instructions: Optional[str] = None

class OrderCheck(BaseModel):
    complete: bool
    order: Optional[TailoringOrder] = None

sales_agent = create_agent(model=llm, tools=[get_price,is_open,search_faq],
    system_prompt="""You are Sales & Support for a tailoring shop. Be polite and brief.
Never invent services, prices, hours or delivery promises. For orders collect customer name,
phone, garment, service, quantity and requested delivery date. Ask for missing details.
Never say an order is confirmed; the owner must approve it.""")
checker = llm.with_structured_output(OrderCheck)

def _resolve_price(garment: str, service: str):
    svc = (service or "").lower().strip()
    gar = (garment or "").lower().strip()
    if svc in SERVICES:
        return SERVICES[svc]
    combined = f"{gar} {svc}".strip()
    if combined in SERVICES:
        return SERVICES[combined]
    return None

def sales(state):
    history = state.get("history") or []
    msgs = history + [HumanMessage(content=state["message"])]
    result = sales_agent.invoke({"messages": msgs})
    update = {"reply": result["messages"][-1].content, "done": state.get("done", []) + ["sales"]}
    convo_text = "\n".join(getattr(m, "content", str(m)) for m in msgs if isinstance(m, HumanMessage))
    try:
        check = checker.invoke(
            "Extract an order ONLY if the customer messages explicitly contain ALL 6 fields: "
            "customer name, phone, garment, service, quantity, and requested delivery date. "
            "Never invent missing values; if any field is missing, return complete=False and order=None.\n"
            f"Customer messages:\n{convo_text}"
        )
    except Exception:
        log.exception("sales: order extraction failed")
        check = None
    if check and check.complete and check.order:
        order = check.order.model_dump()
        price = _resolve_price(order["garment"], order["service"])
        order["estimated_total"] = f"₹{price*order['quantity']:.2f}" if price is not None else "Owner to confirm"
        update["order"] = order
    log.info("sales: order_ready=%s", bool(update.get("order")))
    return update

def marketing(state):
    post = llm.invoke([("system","Write a warm social media post for a tailoring shop. Do not invent prices, offers or services. Under 50 words."),
                       ("human",state["message"])]).content
    log.info("marketing: draft written")
    return {"post":post,"reply":"Draft for owner review:\n"+post,"done":state.get("done",[])+["marketing"]}

def owner_approval(state):
    decision = interrupt({"question":"Owner: approve this tailoring order?","order":state["order"]})
    approved = str(decision).strip().lower() in ("yes","y")
    log.info("owner_approval: approved=%s",approved)
    return {"approved":approved}

def operations(state):
    destination = save_order(state["order"])
    o = state["order"]
    customer_receipt = (
        f"TAILORING ORDER\nCustomer: {o['customer_name']}\n"
        f"Garment: {o['garment']} | Service: {o['service']}\nQuantity: {o['quantity']}\n"
        f"Requested delivery: {o['delivery_date']}\nEstimate: {o['estimated_total']}\n"
        f"Status: Approved"
    )
    owner_receipt = f"{customer_receipt}\nPhone: {o['phone']}\nSaved to: {destination}"
    owner_email = os.getenv("OWNER_EMAIL", "")
    if owner_email.strip():
        send_email(owner_email, f"Tailoring Order: {o['customer_name']} ({o['garment']})", owner_receipt)
    log.info("operations: approved order recorded via %s", destination)
    return {
        "invoice": customer_receipt,
        "reply": "Your order has been approved and recorded.\n" + customer_receipt,
        "done": state.get("done", []) + ["operations"],
    }

def decline(state):
    log.info("decline: owner rejected order; nothing saved")
    return {"reply":"The owner has not approved this order, so it was not saved."}
