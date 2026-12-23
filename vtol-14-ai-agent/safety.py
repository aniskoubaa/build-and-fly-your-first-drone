"""A safety layer for the VTOL, in plain code: the AI cannot talk its way around it.

SafeVTOL checks every tool call BEFORE it reaches PX4.
If a call breaks a rule, nothing moves and the model reads "REFUSED" with the reason.
"""
import math

from vtol_tools import VTOL

FENCE = 600          # meters from home
MIN_HEIGHT = 30      # meters: trees and buildings
MAX_HEIGHT = 120     # meters: the legal limit in many countries
PLANE_HEIGHT = 50    # meters: the switch to plane can lose height


class SafeVTOL(VTOL):
    def check(self, name, args):
        height = args.get("height")
        if height is not None and not MIN_HEIGHT <= height <= MAX_HEIGHT:
            return f"REFUSED by safety: fly between {MIN_HEIGHT} and {MAX_HEIGHT} m, not {height} m."
        if name == "fly_to" and math.hypot(args["north"], args["east"]) > FENCE:
            return f"REFUSED by safety: that point is outside the {FENCE} m fence."
        if name == "to_plane" and self.position()[2] < PLANE_HEIGHT - 2:
            return f"REFUSED by safety: climb to {PLANE_HEIGHT} m before switching to plane."
        if name == "look" and self.mode() != "hover":
            return "REFUSED by safety: a plane is too fast and tilted for a clear photo. Switch to hover first."
        return None  # no rule broken

    def run(self, name, args):
        problem = self.check(name, args)
        if problem:
            return problem, None
        return super().run(name, args)
