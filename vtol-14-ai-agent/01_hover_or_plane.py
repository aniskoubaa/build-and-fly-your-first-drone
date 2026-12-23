"""Step 1, no AI: why a VTOL? Fly 450 m east and back, once as a multicopter, once as a plane.

    python 01_hover_or_plane.py hover
    python 01_hover_or_plane.py plane
"""
import sys
import time

from vtol_tools import VTOL

how = sys.argv[1] if len(sys.argv) > 1 else "plane"
vtol = VTOL()
print(vtol.takeoff(60))
start = time.time()
if how == "plane":
    print(vtol.to_plane())
print(vtol.fly_to(0, 450, 60))
print(f"There after {time.time() - start:.0f} s.")
print(vtol.return_home())
print(f"Flight as {how}: {time.time() - start:.0f} s from the top of the climb to the landing.")
