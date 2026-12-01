import logging
from typing import Optional
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langgraph.types import interrupt

from src.tools import llm, SERVICES, get_price, is_open, search_faq, save_order

log = logging.getLogger("team")

class TailoringOrder(BaseModel):
    """Structured order handed from Sales to Owner and Operations."""
    customer_name: str = Field(description="Customer name")
    phone: str = Field(description="Contact phone number")
    garment: str = Field(description="Garment type")
    service: str = Field(description="Requested tailoring service")
    quantity: int = Field(ge=1)
    delivery_date: str = Field(description="Requested delivery date")
    measurements: Optional[str] = None
    instructions: Optional[str] = None
    estimated_total: str = Field(description="Confirmed total or Owner to confirm")

class OrderCheck(BaseModel):
    complete: bool = Field(description="True only when all required order details are present")
    order: Optional[TailoringOrder] = None

SALES_PROMPT = """You are Sales & Customer Support for a tailoring shop.
Answer politely and briefly. Use get_price, is_open and search_faq when useful.
Never invent services, prices, hours, policies or delivery promises.
For orders collect customer name, phone, garment, service, quantity and requested delivery date.
Ask for missing details. Never say an order is confirmed; the owner must approve it."""

sales_agent = create_agent(model=llm, tools=[get_price, is_open, search_faq], system_prompt=SALES_PROMPT)
checker = llm.with_structured_output(OrderCheck)

def sales(state: dict) -> dict:
    response = sales_agent.invoke({"messages": [HumanMessage(content=state["message"])]})
    update = {"reply": response["messages"][-1].content, "done": state.get("done", []) + ["sales"]}
    check = checker.invoke(
        "Extract a tailoring order only if this message contains customer name, phone, garment, "
        "service, quantity and requested delivery date. Never invent missing information. Message: "
        + state["message"]
    )
    if check.complete and check.order:
        order = check.order.model_dump()
        price = SERVICES.get(order["service"].lower().strip())
        order["estimated_total"] = f"Rs {price * order['quantity']}" if price is not None else "Owner to confirm"
        update["order"] = order
    log.info("sales: order_ready=%s", bool(update.get("order")))
    return update

def marketing(state: dict) -> dict:
    post = llm.invoke([
        ("system", "Write a warm social media post for a tailoring shop. Do not invent prices, offers, services or guarantees. Under 50 words."),
        ("human", state["message"]),
    ]).content
    log.info("marketing: draft written")
    return {"post": post, "reply": "Draft for owner review:\n" + post,
            "done": state.get("done", []) + ["marketing"]}

def owner_approval(state: dict) -> dict:
    decision = interrupt({"question": "Owner: approve this tailoring order?", "order": state["order"]})
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved, "done": state.get("done", []) + ["owner_approval"]}

def operations(state: dict) -> dict:
    order = state["order"]
    save_order(order)
    receipt = (f"TAILORING ORDER\nCustomer: {order['customer_name']}\n"
               f"{order['quantity']} x {order['garment']} — {order['service']}\n"
               f"Requested delivery: {order['delivery_date']}\n"
               f"Estimate: {order['estimated_total']}\nStatus: Owner approved")
    log.info("operations: order saved")
    return {"invoice": receipt, "reply": "Order approved and recorded.\n" + receipt,
            "done": state.get("done", []) + ["operations"]}

def decline(state: dict) -> dict:
    log.info("decline: owner rejected order")
    return {"reply": "The owner has not approved this order. The shop will contact you if it can proceed."}
