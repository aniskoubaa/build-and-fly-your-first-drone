"""Step 2: an AI agent flies the VTOL on a long-range search.

The model gets one mission in words, the VTOL tools, and the safety layer.
It decides by itself when to be a plane (to travel) and when to hover (to look).

    python 02_vtol_agent.py claude      (or gpt, or gemini)
"""
import sys

from agent import SYSTEM, run_agent
from models import Brain
from safety import SafeVTOL
from vtol_tools import TOOLS

MISSION = ("A red car was reported about 450 m east of home, give or take 60 m. "
           "Find it, and tell me where it is in meters north and east of home. "
           "Then come back home.")

name = sys.argv[1] if len(sys.argv) > 1 else "claude"
vtol = SafeVTOL()
brain = Brain(name, system=SYSTEM, tools=TOOLS)
print("Mission:", MISSION)
print("Report:", run_agent(brain, vtol, MISSION))
