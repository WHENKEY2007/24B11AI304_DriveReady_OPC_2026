"""
Day 7: Human-in-the-Loop (HITL) Approval Workflows with LangGraph
Entrypoint script for Day 7 tailoring order management and approval workflow.
"""

import sys
import os
from pathlib import Path

# Add TailoringAgent directory to sys.path and set working directory
agent_dir = Path(__file__).resolve().parent / "TailoringAgent"
if str(agent_dir) not in sys.path:
    sys.path.insert(0, str(agent_dir))

os.chdir(agent_dir)

from main import main

if __name__ == "__main__":
    main()
