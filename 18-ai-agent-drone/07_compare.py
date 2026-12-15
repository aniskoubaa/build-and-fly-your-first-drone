"""Step 7: the same search mission, three AI pilots. Who finds the red car?

Every pilot gets the same mission, the same tools, the same safety layer and the same start.
Only the model changes. We measure: found or not, time, tool calls and tokens.

    python 07_compare.py                 (all three, one run each)
    python 07_compare.py gemini 3        (one model, three runs)
Every run is added to scores.csv, so you can run the pilots one at a time.
"""
import csv
import math
import sys
import time
from importlib import import_module

from agent import SYSTEM, run_agent
from drone_tools import TOOLS
from models import Brain

SafeDrone = import_module("05_safety").SafeDrone

RED_CAR = (38, 22)  # where we parked it in Gazebo (meters north, east). The pilots do not know this.
MISSION = ("A red car is parked somewhere within 60 m of home. Find it, "
           "hover 10 m above it, and tell me where it is in meters north and east of home. "
           "Then come back home.")

pilots = [sys.argv[1]] if len(sys.argv) > 1 else ["claude", "gpt", "gemini"]
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 1
drone = SafeDrone()

for name in pilots:
    for run in range(runs):
        print(f"\n===== {name}, run {run + 1} =====")
        brain = Brain(name, system=SYSTEM, tools=TOOLS)
        closest, calls = 1e9, 0

        def log(line):  # print, and remember how close the drone came to the car
            global closest, calls
            print(line)
            if line.startswith("[act]"):
                calls += 1
            north, east, height = drone.position()
            closest = min(closest, math.dist((north, east), RED_CAR))

        start = time.time()
        report = run_agent(brain, drone, MISSION, log=log)
        found = closest < 4
        with open("scores.csv", "a", newline="") as f:
            csv.writer(f).writerow([name, found, round(time.time() - start), calls, brain.tokens])
        print("Report:", report)
        if drone.telemetry.armed():  # same start for the next pilot: back home, on the ground
            drone.return_home()

print("\n pilot    found   time    tool calls   tokens")
for name, found, seconds, calls, tokens in csv.reader(open("scores.csv")):
    print(f" {name:8} {'yes' if found == 'True' else 'no':5} {seconds:>5} s   {calls:>6}      {tokens:>7}")
