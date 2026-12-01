# 👥 Day 8: Multi-Agent Supervisor Team with LangGraph

## 📌 Overview
Day 8 implements a **supervisor-orchestrated multi-agent team** using **LangGraph** and **Groq** (`openai/gpt-oss-120b`). Built for a tailoring shop, a central **Supervisor** combines deterministic Python routing rules (`CODE RULES FIRST`) with LLM-based structured routing to delegate tasks across **Sales & Support**, **Marketing**, **Owner Approval** (HITL `interrupt()`), and **Operations** (CSV persistence & receipt generation).

---

## 🎯 Key Concepts Covered

1. **Supervisor + Worker Team Architecture (`TeamState`):**
   - **Sales & Support (`sales`):** Answers FAQs/pricing/hours via tools (`get_price`, `is_open`, `search_faq`) and extracts structured `TailoringOrder` records when all required fields are present.
   - **Marketing (`marketing`):** Drafts concise (< 50 words) social media posts for owner review.
   - **Owner Approval (`owner_approval`):** Pauses execution with LangGraph `interrupt()` for human-in-the-loop authorization.
   - **Operations (`operations`):** Saves approved orders to `data/orders.csv` and generates a formatted receipt.
   - **Decline (`decline`):** Handles rejected orders gracefully without writing to storage.

2. **Hybrid Routing (`CODE RULES FIRST` + Structured LLM Decision):**
   - Deterministic Python rules enforce mandatory approval and prevent infinite loops or skipped steps before falling back to `llm.with_structured_output(Decision)`.
   - Configured with `recursion_limit=15` and `GraphRecursionError` handling as a safety net.

3. **Observability & Logging (`team.log`):**
   - Logs supervisor routing decisions, worker completions, and errors to both console and `team.log`.

---

## 🚀 How to Run

1. **Install dependencies:**
   ```bash
   pip install -r Day-8/Tailoring_AI_Day8/Tailoring_AI_Day8/requirements.txt
   ```

2. **Configure API Key:**
   Ensure `GROQ_API_KEY` is set in `.env`.

3. **Run the team:**
   ```bash
   python Day-8/task.py
   ```
   *(Or run directly from `Day-8/Tailoring_AI_Day8/Tailoring_AI_Day8`: `python main.py`)*
