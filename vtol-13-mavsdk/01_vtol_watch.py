import sys
import time
from mavsdk import Mavsdk, Configuration, ComponentType
from mavsdk.plugins.telemetry import Telemetry

config = Configuration.create_with_component_type(ComponentType.GROUND_STATION)
mavsdk = Mavsdk(config)
port = sys.argv[1] if len(sys.argv) > 1 else "14540"
mavsdk.add_any_connection(f"udpin://0.0.0.0:{port}")
drone = mavsdk.first_autopilot(10)
if drone is None:
    raise SystemExit("No drone found")

telemetry = Telemetry(drone)
while not telemetry.health().is_global_position_ok:
    print("Waiting for the GPS...")
    time.sleep(1)

while True:
    state = telemetry.vtol_state().name
    mode = telemetry.flight_mode().name
    altitude = telemetry.position().relative_altitude_m
    airspeed = telemetry.fixedwing_metrics().airspeed_m_s
    print(f"{state:16} {mode:10} alt {altitude:5.1f}  air {airspeed:4.1f}")
    time.sleep(1)
