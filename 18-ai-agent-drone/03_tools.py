"""Step 3: give the model hands (tools).

We describe our drone functions to the model (see TOOLS in drone_tools.py).
The model never runs anything itself. It answers with the NAME of a tool and its INPUTS,
and our code runs it.

    python 03_tools.py claude      (or gpt, or gemini)
"""
import sys

from drone_tools import TOOLS, Drone
from models import Brain

name = sys.argv[1] if len(sys.argv) > 1 else "claude"
drone = Drone()
brain = Brain(name, system="You fly a drone with the tools you have.", tools=TOOLS)

reply = brain.ask("Take off to 15 m.")
for call in reply.calls:
    print(f"{name} asks for: {call.name}({call.args})")
    text, photo = drone.run(call.name, call.args)
    print("Result:", text)

print(drone.land())
