"""The drone's tools: normal Python functions that an AI model is allowed to call.

Each tool returns a short text for the model to read.
look() also returns a photo, so a vision model can see the ground.
Positions are in meters from home: north, east, and height above the ground.
"""
import math
import time

from mavsdk import ComponentType, Configuration, Mavsdk
from mavsdk.plugins.action import Action
from mavsdk.plugins.offboard import Offboard, PositionNedYaw
from mavsdk.plugins.telemetry import Telemetry

from camera import FIELD_OF_VIEW, take_photo

# What the model reads about each tool: its name, what it does, and its inputs.
TOOLS = [
    {"name": "get_status",
     "description": "Get the drone position (meters north and east of home), height, battery and state.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "takeoff",
     "description": "Arm the drone and take off to a height in meters.",
     "parameters": {"type": "object", "properties": {
         "height": {"type": "number", "description": "height in meters"}},
         "required": ["height"]}},
    {"name": "fly_to",
     "description": "Fly to a point given in meters from home. The drone always faces north.",
     "parameters": {"type": "object", "properties": {
         "north": {"type": "number", "description": "meters north of home (negative = south)"},
         "east": {"type": "number", "description": "meters east of home (negative = west)"},
         "height": {"type": "number", "description": "height in meters"}},
         "required": ["north", "east", "height"]}},
    {"name": "look",
     "description": "Take a photo with the down-looking camera. Top of the photo = north, right = east.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "return_home",
     "description": "Fly back home, land and disarm.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "land",
     "description": "Land where the drone is now.",
     "parameters": {"type": "object", "properties": {}}},
]


class Drone:
    def __init__(self, address="udpin://0.0.0.0:14540"):
        mavsdk = Mavsdk(Configuration.create_with_component_type(ComponentType.GROUND_STATION))
        mavsdk.add_any_connection(address)
        system = mavsdk.first_autopilot(10)
        if system is None:
            raise SystemExit("No drone found")
        self.mavsdk = mavsdk
        self.action = Action(system)
        self.telemetry = Telemetry(system)
        self.offboard = Offboard(system)
        while not self.telemetry.health().is_armable:
            print("Waiting for the drone to be ready...")
            time.sleep(1)

    def position(self):
        p = self.telemetry.position_velocity_ned().position
        return p.north_m, p.east_m, -p.down_m

    # ---------- the tools ----------

    def get_status(self):
        north, east, height = self.position()
        battery = self.telemetry.battery().remaining_percent
        flying = "flying" if self.telemetry.in_air() else "on the ground"
        return (f"Position: {north:.1f} m north, {east:.1f} m east, height {height:.1f} m. "
                f"Battery {battery:.0f} %. The drone is {flying}.")

    def takeoff(self, height):
        self.action.set_takeoff_altitude(height)
        self.action.arm()
        self.action.takeoff()
        while self.position()[2] < height * 0.95:
            time.sleep(0.5)
        north, east, _ = self.position()
        self.offboard.set_position_ned(PositionNedYaw(north, east, -height, 0))
        self.offboard.start()  # from now on we send the drone points to fly to
        return f"Took off. Now hovering at {height} m."

    def fly_to(self, north, east, height):
        self.offboard.set_position_ned(PositionNedYaw(north, east, -height, 0))
        for _ in range(120):  # wait until we are there (max 60 s)
            n, e, h = self.position()
            if math.dist((n, e, h), (north, east, height)) < 1.0:
                return f"Arrived at {n:.1f} m north, {e:.1f} m east, height {h:.1f} m."
            time.sleep(0.5)
        return f"Still on the way, now at {n:.1f} m north, {e:.1f} m east, height {h:.1f} m."

    def look(self):
        photo = take_photo()
        height = self.position()[2]
        across = 2 * height * math.tan(FIELD_OF_VIEW / 2)  # meters of ground across the photo
        text = (f"Photo from {height:.0f} m. Top = north, right = east. "
                f"It shows about {across:.0f} m from west to east and {across * 0.75:.0f} m "
                f"from south to north. The drone is at the center of the photo.")
        return text, photo

    def return_home(self):
        self.offboard.stop()
        self.action.return_to_launch()
        while self.telemetry.armed():
            time.sleep(1)
        return "Back home, landed and disarmed."

    def land(self):
        self.offboard.stop()
        self.action.land()
        while self.telemetry.armed():
            time.sleep(1)
        return "Landed and disarmed."

    # ---------- run a tool by its name ----------

    def run(self, name, args):
        """Call the tool the model asked for. Returns (text, photo or None)."""
        if name not in [tool["name"] for tool in TOOLS]:
            return f"There is no tool called {name}.", None
        result = getattr(self, name)(**args)
        if isinstance(result, tuple):
            return result
        return result, None
