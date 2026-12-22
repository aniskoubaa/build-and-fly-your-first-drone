import math
import time
from mavsdk import Mavsdk, Configuration, ComponentType
from mavsdk.plugins.action import Action
from mavsdk.plugins.telemetry import Telemetry
from mavsdk.plugins.mission import Mission, MissionItem, MissionPlan

ROUTE = [(0, 400), (250, 600), (0, 750)]     # waypoints: north, east in metres from home
HEIGHT = 50

config = Configuration.create_with_component_type(ComponentType.GROUND_STATION)
mavsdk = Mavsdk(config)
mavsdk.add_any_connection("udpin://0.0.0.0:14540")
drone = mavsdk.first_autopilot(10)
if drone is None:
    raise SystemExit("No drone found")

action = Action(drone)
telemetry = Telemetry(drone)
mission = Mission(drone)

while not telemetry.health().is_armable:
    print("Waiting for the drone to be ready...")
    time.sleep(1)
home = telemetry.position()


def item(north, east, todo=MissionItem.VehicleAction.NONE):
    point = MissionItem()
    point.latitude_deg = home.latitude_deg + north / 111_111
    point.longitude_deg = home.longitude_deg + east / 111_111 / math.cos(math.radians(home.latitude_deg))
    point.relative_altitude_m = HEIGHT
    point.is_fly_through = True
    point.acceptance_radius_m = 60
    point.vehicle_action = todo
    return point


V = MissionItem.VehicleAction
plan = [item(0, 0, V.TAKEOFF), item(0, 150, V.TRANSITION_TO_FW)]
plan += [item(north, east) for north, east in ROUTE]
plan += [item(0, 150, V.TRANSITION_TO_MC), item(0, 0, V.LAND)]
mission.upload_mission(MissionPlan(plan))
print(f"Mission uploaded: {len(plan)} items")

action.arm()
mission.start_mission()
shown = -1
while not mission.is_mission_finished():
    progress = mission.mission_progress()
    if progress.current != shown:
        shown = progress.current
        print(f"Item {shown + 1} of {progress.total}   {telemetry.vtol_state().name}")
    time.sleep(0.5)

while telemetry.armed():
    time.sleep(1)
print("Landed and disarmed")
