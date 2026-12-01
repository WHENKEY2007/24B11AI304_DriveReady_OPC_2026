"""
Day 8: Multi-Agent Supervisor Team with LangGraph
Entrypoint script for Day 8 tailoring shop multi-agent team.
"""

import sys
import os
from pathlib import Path

# Add Tailoring_AI_Day8 directory to sys.path and set working directory
agent_dir = Path(__file__).resolve().parent / "Tailoring_AI_Day8" / "Tailoring_AI_Day8"
if str(agent_dir) not in sys.path:
    sys.path.insert(0, str(agent_dir))

os.chdir(agent_dir)

from main import main

if __name__ == "__main__":
    main()
