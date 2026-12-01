import json, logging
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from src.tools import llm
from src.agents import sales, marketing, owner_approval, operations, decline

log = logging.getLogger("team")

class TeamState(TypedDict, total=False):
    message: str
    reply: str
    order: dict
    approved: bool
    invoice: str
    post: str
    done: list
    next: str

class Decision(BaseModel):
    next: Literal["sales", "marketing", "FINISH"]
    reason: str = Field(description="Short reason for routing")

PROMPT = """You supervise a tailoring shop team.
Choose marketing only when the OWNER asks for a social media post or promotion wording.
Choose sales for a customer question or order request.
Choose FINISH for an already handled or unrelated request.
The Python code controls owner approval and order saving."""

decider = llm.with_structured_output(Decision)

def supervisor(state: TeamState) -> dict:
    done = state.get("done", [])

    # CODE RULES FIRST: do not let the LLM skip approval or repeat a completed worker.
    if state.get("approved") is True and "operations" not in done:
        nxt, reason = "operations", "owner approved; operations may save"
    elif state.get("approved") is False:
        nxt, reason = "FINISH", "owner rejected the order"
    elif "order" in state and "owner_approval" not in done:
        nxt, reason = "owner_approval", "complete order needs owner approval"
    elif "operations" in done or "marketing" in done or "sales" in done:
        nxt, reason = "FINISH", "worker has completed this request"
    else:
        decision = decider.invoke([
            ("system", PROMPT),
            ("human", json.dumps({"message": state.get("message", ""), "done": done})),
        ])
        nxt, reason = decision.next, decision.reason

    log.info("supervisor -> %s (%s)", nxt, reason)
    return {"next": nxt}

def route(state: TeamState) -> str:
    return state["next"]

def approval_route(state: TeamState) -> str:
    return "operations" if state.get("approved") else "decline"

builder = StateGraph(TeamState)
for node, fn in [
    ("supervisor", supervisor), ("sales", sales), ("marketing", marketing),
    ("owner_approval", owner_approval), ("operations", operations), ("decline", decline),
]:
    builder.add_node(node, fn)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges("supervisor", route, {
    "sales": "sales", "marketing": "marketing",
    "owner_approval": "owner_approval", "operations": "operations", "FINISH": END,
})
builder.add_conditional_edges("owner_approval", approval_route, {
    "operations": "operations", "decline": "decline",
})
for worker in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(worker, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())
