"""Step 3: the same long-range search, three AI pilots: Claude, GPT and Gemini.

Same mission, same tools, same safety layer, same start. Only the model changes.
We measure: found or not, the error of the reported position, time, tool calls and tokens.

    python 03_compare.py                 (all three, one run each)
    python 03_compare.py gemini          (one model)
Every run is added to scores.csv.
"""
import csv
import math
import re
import sys
import time

from agent import SYSTEM, run_agent
from models import Brain
from safety import SafeVTOL
from vtol_tools import TOOLS

MISSION = ("A red car was reported about 450 m east of home, give or take 60 m. "
    "Find it, and tell me where it is in meters north and east of home. "
    "Then come back home.")
RED_CAR = (-20, 430)  # where we parked it in Gazebo (north, east). The pilots do not know this.



def position_error(report):
    """Read "N m north" (or south) and "E m east" (or west) in the report: distance to the real car."""
    def read(words):
        found = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:m|meters|metres)?\s*(" + words + ")", report)
        if not found:
            return None
        value = float(found.group(1))
        return -value if found.group(2) in ("south", "west") else value
    north, east = read("north|south"), read("east|west")
    if north is None or east is None:
        return None
    return math.dist((north, east), RED_CAR)


pilots = sys.argv[1:] or ["claude", "gpt", "gemini"]
vtol = SafeVTOL()

for name in pilots:
    print(f"\n===== {name} =====")
    brain = Brain(name, system=SYSTEM, tools=TOOLS)
    calls = 0

    def log(line):
        global calls
        print(line)
        calls += line.startswith("[act]")

    start = time.time()
    report = run_agent(brain, vtol, MISSION, log=log)
    error = position_error(report or "")
    with open("scores.csv", "a", newline="") as f:
        csv.writer(f).writerow([name, round(time.time() - start), calls, brain.tokens,
                                "" if error is None else round(error)])
    print("Report:", report)
    if vtol.telemetry.armed():  # same start for the next pilot: back home, on the ground
        vtol.return_home()

print("\n pilot    time    tool calls   tokens    error")
for name, seconds, calls, tokens, error in csv.reader(open("scores.csv")):
    print(f" {name:8} {seconds:>5} s   {calls:>6}      {tokens:>7}   {error:>4} m")
