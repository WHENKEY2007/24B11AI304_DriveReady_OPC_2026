import logging, uuid
from dotenv import load_dotenv
from langgraph.types import Command
from langgraph.errors import GraphRecursionError

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    handlers=[logging.FileHandler("team.log", encoding="utf-8"), logging.StreamHandler()],
)

from src.team import graph

def main():
    print("Tailoring Shop AI Team")
    print("Enter a customer message, or begin with 'Owner:' for owner requests. Type 'quit' to stop.")
    while True:
        message = input("\n> ").strip()
        if message.lower() == "quit":
            break
        if not message:
            continue
        config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 15}
        try:
            result = graph.invoke({"message": message, "done": []}, config=config)
            while "__interrupt__" in result:
                for pause in result["__interrupt__"]:
                    print("\nOWNER APPROVAL REQUIRED")
                    print(pause.value.get("order", pause.value))
                answer = input("Approve? yes/no: ").strip().lower()
                while answer not in {"yes", "no", "y", "n"}:
                    answer = input("Please type yes or no: ").strip().lower()
                result = graph.invoke(Command(resume=answer), config=config)
            print("\nBot:", result.get("reply", "The team finished this request."))
        except GraphRecursionError:
            logging.getLogger("team").exception("Graph recursion limit reached")
            print("Bot: The team could not finish routing this request. The owner will follow up.")
        except Exception:
            logging.getLogger("team").exception("Unexpected error")
            print("Bot: Sorry, something went wrong. Please try again.")

if __name__ == "__main__":
    main()
