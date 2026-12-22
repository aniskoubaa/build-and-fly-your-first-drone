# VTOL with PX4, episode 13: Fly a VTOL from Python with MAVSDK

Video: https://youtu.be/oknVbAcO7tg (English) · https://youtu.be/3GL2xvwpQbc (Arabic)

Three Python programs with MAVSDK 4 for a quadplane (PX4 `standard_vtol`) in the Gazebo simulator. MAVSDK talks
MAVLink to PX4 on UDP port 14540: no Agent and no ROS 2.

| File | What it does |
|---|---|
| `01_vtol_watch.py` | Prints the VTOL state, the flight mode, the altitude and the airspeed once per second. Optional argument: the UDP port (default 14540) |
| `02_transition.py` | Arms, takes off to 60 m, asks for the plane in Takeoff mode (refused) and again in Hold (accepted), circles 40 s as a plane, back to multicopter, Return and landing |
| `03_vtol_mission.py` | Uploads a 7-item VTOL mission (takeoff, transition to plane 150 m east, three waypoints, back transition, land), starts it and prints each new item until the landing |

## Tested with

- Ubuntu 24.04, Python 3.12
- PX4-Autopilot v1.17.0, Gazebo Harmonic, model `gz_standard_vtol`
- MAVSDK for Python 4.7.0 (`pip install mavsdk`; since 4.0 the package is the native binding with a simple,
  synchronous API). On Ubuntu 24.04 install it in a virtual environment (`python3 -m venv ~/venv && source ~/venv/bin/activate`).

## Run

Terminal 1, PX4 with the VTOL in Gazebo (wait for `Ready for takeoff`):
```bash
cd ~/PX4-Autopilot
PX4_GZ_WORLD=baylands make px4_sitl gz_standard_vtol
```

Open QGroundControl: PX4 1.17 will not arm with no ground station connected.

Terminal 2 and 3:
```bash
python3 01_vtol_watch.py 14030     # the watch, on PX4's second port (see the note below)
python3 02_transition.py           # or 03_vtol_mission.py
```

## Notes

- **One UDP port, one listener.** Two programs that both listen on `udpin://0.0.0.0:14540` do not share it: one of
  them stops receiving. PX4 SITL also sends MAVLink on port 14030, so the watch runs there.
- **Trap 1: `COMMAND_DENIED` may mean "not now".** In Takeoff mode PX4 answers the transition with result 1,
  `TEMPORARILY_REJECTED`. MAVSDK's `ActionResult` has no such value, so it raises `ActionError` with `COMMAND_DENIED`.
  Check the flight mode and ask again: in Hold, the same request is accepted.
- **Trap 2: a value read just after a command can be old.** `action.arm()` returns at PX4's `COMMAND_ACK`, but
  `telemetry.armed()` comes from the next `HEARTBEAT` (once per second). Our first version looped `while
  telemetry.armed()` and ended at once, while PX4 flew the mission alone. The fix: loop until
  `mission.is_mission_finished()`, then wait for the disarm.
- `transition_to_fixedwing()` sends the same MAVLink command as our ROS 2 node in episode 12: 3000
  (`MAV_CMD_DO_VTOL_TRANSITION`), param1 4 = plane, 3 = quad.
- MAVSDK turns a `MissionItem.vehicle_action` into extra MAVLink items: our 7 items became 10 in PX4 (a takeoff,
  waypoints, two commands 3000 and a land). The action runs at its item: the drone flies to item 2 as a quad and
  becomes a plane only there.
- The stock model is very close to the transition airspeed limit; for the video we set `param set VT_F_TR_OL_TM 8`
  in the PX4 shell (see episode 12).
