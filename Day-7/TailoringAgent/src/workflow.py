from typing import Optional, TypedDict, Any

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt

from src.models import TailoringOrder
from src.storage import save_order

class TailoringState(TypedDict):
    raw_order: dict[str, Any]
    order: Optional[dict[str, Any]]
    approved: Optional[bool]
    message: str

def build_workflow(unsafe_save_before_approval: bool = False):
    """Build a four-node graph; unsafe mode exists only for the class experiment."""

    def customer_assistant(state: TailoringState):
        # main.py collects the customer's answers before invoking the graph.
        return {"message": "Customer Assistant collected the request."}

    def prepare_order(state: TailoringState):
        order = TailoringOrder.model_validate(state["raw_order"])
        return {
            "order": order.model_dump(),
            "message": "Order Manager validated the order details.",
        }

    def owner_approval(state: TailoringState):
        order = TailoringOrder.model_validate(state["order"])

        if unsafe_save_before_approval:
            # DELIBERATELY UNSAFE: this write occurs before the owner responds.
            save_order(order)

        decision = interrupt({
            "message": "Review this order. Approve it to continue, or reject it.",
            "order": order.model_dump(),
            "unsafe_demo": unsafe_save_before_approval,
        })
        approved = bool(decision.get("approved", False))
        return {
            "approved": approved,
            "message": "Owner approved the order." if approved else "Owner rejected the order.",
        }

    def save_approved_order(state: TailoringState):
        order = TailoringOrder.model_validate(state["order"])
        path = save_order(order)
        return {"message": f"Approved order saved to {path}."}

    graph = StateGraph(TailoringState)
    graph.add_node("customer_assistant", customer_assistant)
    graph.add_node("prepare_order", prepare_order)
    graph.add_node("owner_approval", owner_approval)
    graph.add_node("save_order", save_approved_order)

    graph.add_edge(START, "customer_assistant")
    graph.add_edge("customer_assistant", "prepare_order")
    graph.add_edge("prepare_order", "owner_approval")

    def route_after_approval(state: TailoringState):
        return "save" if state["approved"] else "reject"

    graph.add_conditional_edges(
        "owner_approval",
        route_after_approval,
        {"save": "save_order", "reject": END},
    )
    graph.add_edge("save_order", END)

    # Checkpointing plus a stable thread_id allows interrupt/resume.
    return graph.compile(checkpointer=MemorySaver())
