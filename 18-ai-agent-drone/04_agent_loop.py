"""Step 4: the agent flies a whole mission by itself.

We give one sentence. The model decides every step, sees the result, and decides again.
The loop itself is in agent.py (about 20 lines).

    python 04_agent_loop.py claude      (or gpt, or gemini)
"""
import sys

from agent import SYSTEM, run_agent
from drone_tools import TOOLS, Drone
from models import Brain

name = sys.argv[1] if len(sys.argv) > 1 else "claude"
drone = Drone()
brain = Brain(name, system=SYSTEM, tools=TOOLS)

mission = "Take off to 20 m, fly a square with 30 m sides, then come back home."
print("Mission:", mission)
print("Report:", run_agent(brain, drone, mission))
