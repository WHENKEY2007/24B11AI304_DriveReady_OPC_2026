# 🛡️ Day 7: Human-in-the-Loop (HITL) Approval Workflows with LangGraph

## 📌 Overview
Day 7 demonstrates **Human-in-the-Loop (HITL)** orchestration in agentic applications using **LangGraph**. Built around the **Balu Tailors** shop scenario, this workflow collects customer tailoring requests, validates them through a structured Pydantic model, pauses execution for mandatory owner approval using `interrupt()`, and resumes execution with `Command(resume=...)`. It also includes an intentional "break-it-on-purpose" experiment highlighting the dangers of triggering side effects before human authorization.

---

## 🎯 Key Concepts Covered

1. **Structured Agent Hand-off (`TailoringOrder`):**
   - The Customer Assistant captures raw user specifications (name, phone, garment, service, quantity, delivery date, measurements).
   - The Order Manager validates inputs into a clean Pydantic model (`TailoringOrder`) before entering the workflow.

2. **Human-in-the-Loop with LangGraph `interrupt()`:**
   - Pausing execution at the `owner_approval` node using LangGraph's native `interrupt()` primitive.
   - Displaying complete order details to the shop owner and waiting for an interactive human authorization decision (`yes` or `no`).

3. **Resuming Workflows with `Command(resume=...)`:**
   - Resuming graph execution on the exact same `thread_id` via `Command(resume={"approved": ...})`.
   - Backed by LangGraph's `MemorySaver` checkpointer to preserve thread state during pauses.

4. **Conditional Execution & Safe State Routing:**
   - Routing orders based on human authorization:
     ```
     START ──► [customer_assistant] ──► [prepare_order] ──► [owner_approval]
                                                                    │
                                                            (route_after_approval)
                                                             ├── "save"   ──► [save_order] ──► END
                                                             └── "reject" ──► END
     ```
   - Approved orders are appended to `data/orders.csv`.
   - Rejected orders terminate cleanly at `END` without modifying storage.

5. **Break-it-on-Purpose Side-Effect Experiment:**
   - Demonstrating why order-of-operations matters in agentic workflows:
     - **Safe Mode (`UNSAFE_SAVE_BEFORE_APPROVAL=false`):** Disk writes only happen **after** explicit human approval.
     - **Unsafe Mode (`UNSAFE_SAVE_BEFORE_APPROVAL=true`):** Writing to storage before the interrupt leaves orphaned records if the human later rejects the action.

---

## 🚀 How to Run

### 1. Setup & Installation
Ensure dependencies are installed:
```bash
pip install langgraph langchain-core pydantic python-dotenv
```

### 2. Run the Workflow
Execute the Day 7 task:
```bash
python Day-7/task.py
```
*(Or navigate to the agent package: `cd Day-7/TailoringAgent && python main.py`)*

### 3. Verification & Order Counting
Check how many orders were successfully approved and saved:
```bash
python Day-7/TailoringAgent/count_orders.py
```

---

## 🧪 Break-it-on-Purpose Experiment

1. Set `UNSAFE_SAVE_BEFORE_APPROVAL=true` in your environment or `.env`.
2. Run `python Day-7/task.py`, enter test order details, and reply `no` at the approval prompt.
3. Run `python Day-7/TailoringAgent/count_orders.py` — observe that the rejected order was written to disk before authorization.
4. Set `UNSAFE_SAVE_BEFORE_APPROVAL=false` to restore safe operation.
