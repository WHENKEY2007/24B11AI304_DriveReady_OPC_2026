import json, logging
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from src.tools import llm
from src.agents import sales,marketing,owner_approval,operations,decline

log=logging.getLogger("team")
class TeamState(TypedDict,total=False):
    message:str
    history:list
    reply:str
    order:dict
    approved:bool
    invoice:str
    post:str
    done:list
    next:str
class Decision(BaseModel):
    next:Literal["sales","marketing","FINISH"]
    reason:str=Field(description="Short routing reason")
decider=llm.with_structured_output(Decision)
PROMPT="""You supervise a tailoring shop. Choose marketing only for an OWNER request
to write a social post/caption. Choose sales for customer questions and orders.
Choose FINISH for unrelated requests. Python rules control approval and saving."""
def supervisor(state:TeamState):
    done=state.get("done",[])
    if state.get("approved") is True and "operations" not in done:
        nxt,why="operations","owner approved; operations may save"
    elif state.get("approved") is False or "operations" in done:
        nxt,why="FINISH","owner rejected" if state.get("approved") is False else "order saved"
    elif "order" in state:
        nxt,why="owner_approval","complete order needs owner approval"
    elif any(x in done for x in ["sales","marketing","operations"]):
        nxt,why="FINISH","worker already handled request"
    else:
        hist = [getattr(m, "content", str(m)) for m in (state.get("history") or [])[-4:]]
        d=decider.invoke([("system",PROMPT),("human",json.dumps({"message":state.get("message",""),"recent_history":hist,"done":done}))])
        nxt,why=d.next,d.reason
    log.info("supervisor -> %s (%s)",nxt,why)
    out={"next":nxt}
    if nxt=="FINISH" and not state.get("reply"):
        out["reply"]="I can help with tailoring services, pricing questions, and orders. Use /menu to view our services."
    return out
def route(s): return s["next"]
def approval_route(s): return "operations" if s.get("approved") else "decline"
builder=StateGraph(TeamState)
for name,fn in [("supervisor",supervisor),("sales",sales),("marketing",marketing),
                ("owner_approval",owner_approval),("operations",operations),("decline",decline)]:
    builder.add_node(name,fn)
builder.add_edge(START,"supervisor")
builder.add_conditional_edges("supervisor",route,{"sales":"sales","marketing":"marketing",
    "owner_approval":"owner_approval","operations":"operations","FINISH":END})
builder.add_conditional_edges("owner_approval",approval_route,{"operations":"operations","decline":"decline"})
for node in ["sales","marketing","operations","decline"]: builder.add_edge(node,"supervisor")
graph=builder.compile(checkpointer=InMemorySaver())
