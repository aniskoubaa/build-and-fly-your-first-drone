"""Step 6: give the agent eyes.

The look() tool sends the camera photo to the model. Claude, GPT and Gemini are
vision-language models (VLMs): they read photos as well as text.
The model sees the ground, describes it, and can work out where things are in meters.

    python 06_look.py claude      (or gpt, or gemini)
"""
import sys

from agent import SYSTEM, run_agent
from models import Brain
from drone_tools import TOOLS
from importlib import import_module

SafeDrone = import_module("05_safety").SafeDrone  # file names that start with a number need this

name = sys.argv[1] if len(sys.argv) > 1 else "claude"
drone = SafeDrone()
brain = Brain(name, system=SYSTEM, tools=TOOLS)

mission = ("Take off to 20 m, fly to 30 m north and 15 m east, look down and describe what you see. "
           "If you see a car, say its color and estimate where it is, in meters north and east of home. "
           "Then come back home.")
print("Mission:", mission)
print("Report:", run_agent(brain, drone, mission))
