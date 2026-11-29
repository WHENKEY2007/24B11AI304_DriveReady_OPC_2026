# 🕸️ Day 6: Multi-Agent Orchestration & Intent Routing with LangGraph

## 📌 Overview
Day 6 focuses on building a **hierarchical multi-agent workflow** using **LangGraph's `StateGraph`**. Using the **Balu Tailors** domain, we design an intelligent orchestrator that classifies user intent, routes queries through conditional edges to specialized sub-agents (**FAQ Agent** vs **Order Intake Agent**), handles greetings and general queries directly, and streams real-time state updates across nodes.

---

## 🎯 Key Concepts Covered

1. **Typed Graph State (`TailoringState`):**
   - Defining structured conversation state using `TypedDict` containing:
     - `message`: Incoming user utterance.
     - `intent`: Classified category (`order`, `faq`, `other`).
     - `reply`: Generated assistant response.

2. **Intent Classification & Validation:**
   - Classifying customer input with Pydantic-validated `Intent` schemas:
     - `order`: Inquiries about booking or customizing new stitching/alterations.
     - `faq`: Questions about garment pricing, policies, customer records, and general shop info.
     - `other`: Conversational greetings, thank-yous, and closings.

3. **Specialized Sub-Agent Delegation:**
   - Decoupling responsibilities across specialized agents:
     - **FAQ Agent (`faq_agent`):** Equipped with `[get_price, find_customer]` and strict instructions to deliver pricing and customer status without taking orders.
     - **Order Agent (`order_agent`):** Equipped with `[get_price, find_customer, log_order]` to systematically gather missing measurements, garment types, cloth color, delivery dates, and advance payments before committing orders.

4. **LangGraph StateGraph & Conditional Routing:**
   - Assembling workflow nodes (`classify`, `faq`, `order`, `other`).
   - Defining conditional branching with `add_conditional_edges`:
     ```
     START ──► [classify] ──(route_by_intent)──┬──► [faq]   ──► END
                                               ├──► [order] ──► END
                                               └──► [other] ──► END
     ```

5. **Streaming State & Node Observability:**
   - Inspecting granular state transitions across nodes using `graph.stream(initial_state, stream_mode="updates")`.
   - Executing end-to-end multi-turn dialogues with `graph.invoke(initial_state)`.

---

## 🚀 How to Run

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/WHENKEY2007/24B11AI304_DriveReady_OPC_2026/blob/main/Day-6/task.py)

### Prerequisites & Execution:
1. **Install dependencies:**
   ```bash
   pip install langchain langchain-groq langgraph gspread pydantic python-dotenv
   ```

2. **Configure API Key:**
   - Ensure your Groq API key is set in `.env`:
     ```env
     GROQ_API_KEY=gsk_your_groq_key_here
     ```

3. **Run the task:**
   ```bash
   python Day-6/task.py
   ```
