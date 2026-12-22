# VTOL with PX4, episode 12: Fly a VTOL with ROS 2 in Python

Video: https://youtu.be/l4F2-tbSbOE (English) · https://youtu.be/JS9JFthUyUg (Arabic)

Three ROS 2 Python nodes for a quadplane (PX4 `standard_vtol`) in the Gazebo simulator, through the uXRCE-DDS bridge.

| File | What it does |
|---|---|
| `01_vtol_state.py` | Reads the VTOL state, the vehicle type, the airspeed and the altitude, prints them once per second |
| `02_transition.py` | Arms, takes off, asks PX4 for the transition to plane (`VEHICLE_CMD_DO_VTOL_TRANSITION`, 3000), circles as a plane, asks for the multicopter, returns and lands. Prints every answer (`vehicle_command_ack`) and stops on a quad-chute |
| `03_offboard_plane.py` | A whole flight in Offboard mode: climbs as a quad to 50 m, transition, three waypoints as a plane, back transition 150 m before home, Land |

## Tested with

- Ubuntu 24.04, ROS 2 Jazzy
- PX4-Autopilot v1.17.0, Gazebo Harmonic, model `gz_standard_vtol`
- Micro XRCE-DDS Agent v2.4.3, `px4_msgs` branch `release/1.17`

Install steps: see [`../13-ros2-px4/README.md`](../13-ros2-px4/README.md#install-one-time) (same setup).

## Run

Terminal 1, the Agent:
```bash
MicroXRCEAgent udp4 -p 8888
```

Terminal 2, PX4 with the VTOL in Gazebo (wait for `Ready for takeoff`):
```bash
cd ~/PX4-Autopilot
PX4_GZ_WORLD=baylands make px4_sitl gz_standard_vtol
```

Open QGroundControl: PX4 1.17 will not arm with no ground station connected.

Terminal 3:
```bash
source /opt/ros/jazzy/setup.bash
source ~/ws/install/setup.bash
python3 01_vtol_state.py      # keep it running, and in terminal 4:
python3 02_transition.py      # or 03_offboard_plane.py
```

## The three traps (from the video)

1. **Quad-chute.** If the plane is too slow at the end of the transition, PX4 goes back to quad and Return.
   Watch `fixed_wing_system_failure` in `vtol_vehicle_status`, or your node waits for the plane forever.
   The stock model is very close to the airspeed limit; for the video we set `param set VT_F_TR_OL_TM 8` in the PX4 shell.
2. **Zero is not nothing.** A new Python message is full of zeros. For a plane, PX4 reads a zero velocity
   as a path with no direction. Fill the fields you do not use with NaN (`NAN3`, line 13 of `03_offboard_plane.py`).
3. **Stop the stream.** When the step is `land`, the node stops sending setpoints (line 52), so the Land mode can disarm.

## Notes

- `vtol_vehicle_status.vehicle_vtol_state`: 1 transition to plane, 2 transition to quad, 3 multicopter, 4 fixed wing.
- `vehicle_status.vehicle_type` stays 1 (rotary wing) during the transition; it becomes 2 only at the switch.
- PX4 refuses a transition to plane in Takeoff, Land, Return and Orbit (temporarily rejected); ask in Hold.
- PX4 uses NED coordinates: z points down, so 50 m up is `z = -50.0`.
