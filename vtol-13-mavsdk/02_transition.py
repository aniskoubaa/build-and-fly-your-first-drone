import time
from mavsdk import Mavsdk, Configuration, ComponentType
from mavsdk.plugins.action import Action, ActionError
from mavsdk.plugins.telemetry import Telemetry, VtolState

config = Configuration.create_with_component_type(ComponentType.GROUND_STATION)
mavsdk = Mavsdk(config)
mavsdk.add_any_connection("udpin://0.0.0.0:14540")
drone = mavsdk.first_autopilot(10)
if drone is None:
    raise SystemExit("No drone found")

action = Action(drone)
telemetry = Telemetry(drone)


def wait_for(state):
    while telemetry.vtol_state() != state:
        time.sleep(0.2)


def ask_for_plane():
    try:
        action.transition_to_fixedwing()
        print("PX4 says: accepted")
        return True
    except ActionError as error:
        print("PX4 says:", error.result.name)
        return False


while not telemetry.health().is_armable:
    print("Waiting for the drone to be ready...")
    time.sleep(1)

action.set_takeoff_altitude(60)
action.arm()
action.takeoff()
print("Armed, taking off to 60 m")

while telemetry.position().relative_altitude_m < 30:
    time.sleep(0.2)
print("30 m, still in Takeoff. Asking for the plane...")
ask_for_plane()

while telemetry.flight_mode().name != "HOLD":
    time.sleep(0.2)
print("Hold at 60 m. Asking again...")
ask_for_plane()

wait_for(VtolState.FW)
print("Fixed wing! Circling for 40 s")
time.sleep(40)

print("Asking for multicopter...")
action.transition_to_multicopter()
wait_for(VtolState.MC)
print("Multicopter again. Return and land")
action.return_to_launch()

while telemetry.armed():
    time.sleep(1)
print("Landed and disarmed")
