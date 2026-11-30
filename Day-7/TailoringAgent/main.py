from dotenv import load_dotenv
import os
from uuid import uuid4

from langgraph.types import Command
from src.workflow import build_workflow

load_dotenv()

def required(prompt: str) -> str:
    while True:
        answer = input(prompt).strip()
        if answer:
            return answer
        print("Please enter a value.")

def collect_order() -> dict:
    print("\\n=== Tailoring Shop: Customer Assistant ===")
    print("I'll collect the details for your tailoring request.\\n")
    while True:
        try:
            quantity = int(required("Quantity (whole number): "))
            if quantity >= 1:
                break
        except ValueError:
            pass
        print("Quantity must be a whole number greater than zero.")

    return {
        "customer_name": required("Customer name: "),
        "phone": required("Contact phone: "),
        "garment_type": required("Garment (e.g. blouse, kurti, trousers): "),
        "service": required("Service (e.g. stitching, alteration): "),
        "quantity": quantity,
        "delivery_date": required("Requested delivery date: "),
        "measurements": input("Measurements (optional): ").strip() or None,
        "special_instructions": input("Special instructions (optional): ").strip() or None,
    }

def main():
    unsafe = os.getenv("UNSAFE_SAVE_BEFORE_APPROVAL", "false").lower() == "true"
    graph = build_workflow(unsafe_save_before_approval=unsafe)
    config = {"configurable": {"thread_id": str(uuid4())}}
    state = {
        "raw_order": collect_order(),
        "order": None,
        "approved": None,
        "message": "",
    }

    print("\\nOrder Manager: checking the order details...")
    result = graph.invoke(state, config=config)

    # LangGraph pauses here at interrupt(). Resume the same thread after owner input.
    while "__interrupt__" in result:
        for interruption in result["__interrupt__"]:
            print("\\n=== OWNER APPROVAL REQUIRED ===")
            print(interruption.value)
        choice = input("\\nApprove this order? Type yes or no: ").strip().lower()
        while choice not in {"yes", "no"}:
            choice = input("Please type yes or no: ").strip().lower()
        result = graph.invoke(
            Command(resume={"approved": choice == "yes"}),
            config=config,
        )

    print("\\n=== Workflow result ===")
    print(result.get("message", "Workflow finished."))
    print("To count saved rows, run: python count_orders.py")

if __name__ == "__main__":
    main()
