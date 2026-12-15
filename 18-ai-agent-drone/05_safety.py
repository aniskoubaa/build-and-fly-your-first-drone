"""Step 5: a safety layer that the AI cannot talk its way around.

SafeDrone checks every tool call BEFORE it reaches the drone.
These are plain if-statements, not AI: they always give the same answer.
If a call breaks a rule, the drone does not move and the model gets "REFUSED" with the reason.

    python 05_safety.py claude      (or gpt, or gemini)
"""
import math
import sys

from agent import SYSTEM, run_agent
from drone_tools import TOOLS, Drone
from models import Brain

MAX_HEIGHT = 40     # meters
MAX_DISTANCE = 100  # meters from home (a round fence)
MIN_BATTERY = 30    # percent: below this, only return_home and land are allowed


class SafeDrone(Drone):
    def check(self, name, args):
        height = args.get("height", 0)
        if name in ("takeoff", "fly_to") and height > MAX_HEIGHT:
            return f"REFUSED by safety: {height} m is above the height limit of {MAX_HEIGHT} m."
        if name == "fly_to":
            distance = math.hypot(args["north"], args["east"])
            if distance > MAX_DISTANCE:
                return f"REFUSED by safety: that point is {distance:.0f} m from home, the fence is {MAX_DISTANCE} m."
        battery = self.telemetry.battery().remaining_percent
        if name not in ("return_home", "land", "get_status") and battery < MIN_BATTERY:
            return f"REFUSED by safety: battery is {battery:.0f} %. Only return_home or land are allowed."
        return None  # no rule broken

    def run(self, name, args):
        problem = self.check(name, args)
        if problem:
            return problem, None
        return super().run(name, args)


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "claude"
    drone = SafeDrone()
    brain = Brain(name, system=SYSTEM, tools=TOOLS)
    mission = "Take off to 20 m, then fly 300 m north at 120 m height and take a photo."
    print("Mission:", mission)
    print("Report:", run_agent(brain, drone, mission))
