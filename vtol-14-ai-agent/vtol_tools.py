"""The VTOL's tools: normal Python functions that an AI model is allowed to call.

A VTOL flies in two ways:
    hover (multicopter): slow, but it can stop on a point, look down, and land.
    plane (fixed wing):  fast, but it cannot stop. Over a point, it circles.
Positions are in meters from home: north, east, and height above the ground.
"""
import math
import time

from mavsdk import ComponentType, Configuration, Mavsdk
from mavsdk.plugins.action import Action, ActionError
from mavsdk.plugins.telemetry import FlightMode, Telemetry, VtolState

from camera import FIELD_OF_VIEW, take_photo

TOOLS = [
    {"name": "get_status",
     "description": "Get the position (meters north and east of home), height, speed, and the flying mode: hover or plane.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "takeoff",
     "description": "Arm and take off straight up, in hover mode, to a height in meters.",
     "parameters": {"type": "object", "properties": {
         "height": {"type": "number", "description": "height in meters"}},
         "required": ["height"]}},
    {"name": "to_plane",
     "description": "Switch from hover to plane: the fast way to travel far. The VTOL speeds up for a few seconds.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "to_hover",
     "description": "Switch from plane to hover, to stop and look at the ground. "
                    "The VTOL slows down and stops about 50 m further ahead.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "fly_to",
     "description": "Fly to a point in meters from home. In hover mode, the VTOL stops on the point, facing north. "
                    "In plane mode, it cannot stop: it circles around the point, about 80 m away from it.",
     "parameters": {"type": "object", "properties": {
         "north": {"type": "number", "description": "meters north of home (negative = south)"},
         "east": {"type": "number", "description": "meters east of home (negative = west)"},
         "height": {"type": "number", "description": "height in meters"}},
         "required": ["north", "east", "height"]}},
    {"name": "look",
     "description": "Take a photo with the down-looking camera. Top of the photo = north, right = east.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "return_home",
     "description": "Fly back home, land and disarm. A plane comes back fast and switches to hover just before landing. "
                    "In hover mode it comes back slowly, as a multicopter.",
     "parameters": {"type": "object", "properties": {}}},
]


class VTOL:
    def __init__(self, address="udpin://0.0.0.0:14540"):
        mavsdk = Mavsdk(Configuration.create_with_component_type(ComponentType.GROUND_STATION))
        mavsdk.add_any_connection(address)
        system = mavsdk.first_autopilot(10)
        if system is None:
            raise SystemExit("No drone found")
        self.mavsdk = mavsdk
        self.action = Action(system)
        self.telemetry = Telemetry(system)
        while not self.telemetry.health().is_armable:
            print("Waiting for the VTOL to be ready...")
            time.sleep(1)
        self.home = self.telemetry.home()

    def position(self):
        p = self.telemetry.position_velocity_ned().position
        return p.north_m, p.east_m, -p.down_m

    def speed(self):
        v = self.telemetry.position_velocity_ned().velocity
        return math.hypot(v.north_m_s, v.east_m_s)

    def mode(self):
        state = self.telemetry.vtol_state()
        if state == VtolState.FW:
            return "plane"
        if state == VtolState.MC:
            return "hover"
        return "switching"

    def go(self, north, east, height, yaw=0.0):
        """Send PX4 a point to fly to (latitude, longitude, altitude above sea level)."""
        lat = self.home.latitude_deg + north / 111_320
        lon = self.home.longitude_deg + east / (111_320 * math.cos(math.radians(self.home.latitude_deg)))
        self.action.goto_location(lat, lon, self.home.absolute_altitude_m + height, yaw)

    # ---------- the tools ----------

    def get_status(self):
        north, east, height = self.position()
        return (f"Position: {north:.0f} m north, {east:.0f} m east, height {height:.0f} m. "
                f"Speed {self.speed():.1f} m/s. Mode: {self.mode()}.")

    def takeoff(self, height):
        self.action.set_takeoff_altitude(height)
        self.action.arm()
        self.action.takeoff()
        while self.position()[2] < height - 1:
            time.sleep(0.5)
        while self.telemetry.flight_mode() != FlightMode.HOLD:  # PX4 holds when the takeoff is done
            time.sleep(0.5)
        return f"Took off. Hovering at {self.position()[2]:.0f} m."

    def to_plane(self):
        for attempt in range(5):  # PX4 can answer "not now" (episode 13): ask again
            try:
                self.action.transition_to_fixedwing()
                break
            except ActionError as error:
                answer = error.result.name
                time.sleep(1)
        else:
            return f"PX4 refused the switch to plane: {answer}."
        start = time.time()
        while self.mode() != "plane" and time.time() - start < 30:
            time.sleep(0.5)
        if self.mode() != "plane":  # tell the truth: the switch can fail (quad-chute, episode 9)
            return f"The switch to plane FAILED: still in hover mode. {self.get_status()}"
        return f"Now a plane, after {time.time() - start:.0f} s. Speed {self.speed():.0f} m/s. {self.get_status()}"

    def to_hover(self):
        self.action.transition_to_multicopter()
        start = time.time()
        while self.mode() != "hover" and time.time() - start < 30:
            time.sleep(0.5)
        while self.speed() > 1:  # wait until it has stopped
            time.sleep(0.5)
        return f"Now hovering. {self.get_status()}"

    def fly_to(self, north, east, height):
        self.go(north, east, height)
        start = time.time()
        while time.time() - start < 180:
            n, e, h = self.position()
            distance = math.hypot(n - north, e - east)
            if self.mode() == "plane" and distance < 120 and abs(h - height) < 5:
                return f"Circling around the point as a plane. {self.get_status()}"
            if self.mode() == "hover" and distance < 2 and abs(h - height) < 2:
                return f"Arrived, hovering. {self.get_status()}"
            time.sleep(0.5)
        return f"Still on the way. {self.get_status()}"

    def face_north(self):
        """The photo is north-up only when the nose points north (after a back transition, it may not)."""
        off = lambda: abs((self.telemetry.heading().heading_deg + 180) % 360 - 180)
        if off() > 3:
            self.go(*self.position())  # same point, yaw 0 = north
            while off() > 3:
                time.sleep(0.5)
            time.sleep(1)

    def look(self):
        self.face_north()
        photo = take_photo()
        height = self.position()[2]
        across = 2 * height * math.tan(FIELD_OF_VIEW / 2)  # meters of ground across the photo
        north, east, _ = self.position()
        text = (f"Photo from {height:.0f} m, taken at {north:.0f} m north, {east:.0f} m east. "
                f"Top = north, right = east. It shows about {across:.0f} m from west to east and "
                f"{across * 0.75:.0f} m from south to north. The VTOL is at the center of the photo.")
        return text, photo

    def return_home(self):
        self.action.return_to_launch()
        while not self.telemetry.in_air():
            time.sleep(0.5)
        while self.telemetry.in_air():
            time.sleep(1)
        while self.telemetry.armed():
            time.sleep(1)
        return "Back home, landed and disarmed."

    # ---------- run a tool by its name ----------

    def run(self, name, args):
        """Call the tool the model asked for. Returns (text, photo or None)."""
        if name not in [tool["name"] for tool in TOOLS]:
            return f"There is no tool called {name}.", None
        result = getattr(self, name)(**args)
        if isinstance(result, tuple):
            return result
        return result, None
