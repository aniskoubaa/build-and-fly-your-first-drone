"""Step 2: ask three AI models to plan a mission. No drone yet, only words.

Each model writes a good plan, but it cannot fly: it has no hands.
In step 3 we give it hands, called tools.
"""
from models import Brain

SYSTEM = ("You plan drone flights. Turn the mission into a short numbered list of steps. "
          "Positions are in meters north and east of home.")
MISSION = "Take off to 20 m, fly 40 m north, take a photo of the ground, then come back home and land."

for name in ["claude", "gpt", "gemini"]:
    brain = Brain(name, system=SYSTEM)
    reply = brain.ask(MISSION)
    print(f"----- {name} -----")
    print(reply.text)
    print()
