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
    service: str = Field(description="Tailoring service")
    quantity: int = Field(ge=1)
    delivery_date: str = Field(description="Requested delivery date")
    measurements: Optional[str] = None
    instructions: Optional[str] = None
    estimated_total: str = Field(description="Confirmed amount or Owner to confirm")

class OrderCheck(BaseModel):
    complete: bool
    order: Optional[TailoringOrder] = None

sales_agent = create_agent(model=llm, tools=[get_price,is_open,search_faq],
    system_prompt="""You are Sales & Support for a tailoring shop. Be polite and brief.
Never invent services, prices, hours or delivery promises. For orders collect customer name,
phone, garment, service, quantity and requested delivery date. Ask for missing details.
Never say an order is confirmed; the owner must approve it.""")
checker = llm.with_structured_output(OrderCheck)

def sales(state):
    result = sales_agent.invoke({"messages":[HumanMessage(content=state["message"])]})
    update = {"reply":result["messages"][-1].content, "done":state.get("done",[])+["sales"]}
    check = checker.invoke("Extract an order only if this message includes customer name, phone, garment, service, quantity and requested delivery date. Never invent missing values. Message: "+state["message"])
    if check.complete and check.order:
        order = check.order.model_dump()
        price = SERVICES.get(order["service"].lower().strip())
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
    receipt = (f"TAILORING ORDER\nCustomer: {o['customer_name']}\n"
               f"Garment: {o['garment']} | Service: {o['service']}\nQuantity: {o['quantity']}\n"
               f"Requested delivery: {o['delivery_date']}\nEstimate: {o['estimated_total']}\nSaved to: {destination}")
    owner_email = os.getenv("OWNER_EMAIL", "")
    if owner_email.strip():
        send_email(owner_email, f"Tailoring Order: {o['customer_name']} ({o['garment']})", receipt)
    log.info("operations: approved order recorded via %s",destination)
    return {"invoice":receipt,"reply":"Your order has been approved and recorded.\n"+receipt,
            "done":state.get("done",[])+["operations"]}

def decline(state):
    log.info("decline: owner rejected order; nothing saved")
    return {"reply":"The owner has not approved this order, so it was not saved."}
