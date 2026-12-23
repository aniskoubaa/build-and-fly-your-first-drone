# VTOL with PX4, episode 14: An AI agent flies a VTOL

Video: https://youtu.be/P46rDNIaog0 (English) · https://youtu.be/qDJ27RQcmmQ (Arabic)

The agent from [episode 18 of the drone series](../18-ai-agent-drone/) gets a VTOL. One sentence of mission:
*a red car was reported about 450 m east of home, give or take 60 m; find it, say where it is, come home.*
The AI model decides the rest: plane to travel, hover to look. A plain-code safety layer checks every tool call.

| File | What it does |
|---|---|
| `vtol_tools.py` | The VTOL tools the model can call: `get_status`, `takeoff`, `to_plane`, `to_hover`, `fly_to` (stops in hover, circles as a plane), `look` (a north-up photo), `return_home` |
| `safety.py` | `SafeVTOL`: 600 m fence, 30 to 120 m, switch to plane only above 50 m, photos only in hover |
| `agent.py` | The agent loop: think, act, observe (same as the drone series) |
| `models.py` | One small interface for Claude, GPT and Gemini (same as the drone series) |
| `camera.py` | One photo from the down-looking camera in Gazebo |
| `01_hover_or_plane.py` | No AI: fly 450 m east and back, as a multicopter or as a plane, and time it |
| `02_vtol_agent.py` | The AI agent flies the search: `python 02_vtol_agent.py claude` (or `gpt`, `gemini`) |
| `03_compare.py` | The same mission with several pilots, scores in `scores.csv` |

## Tested with

- Ubuntu 24.04, Python 3.12, PX4-Autopilot v1.17.0, Gazebo Harmonic
- MAVSDK for Python 4.5 (native sync API), anthropic, openai, google-genai (`requirements.txt`)
- Models: `claude-opus-5-5`, `gemini-3.8-flash` (change one line in `MODELS` in `models.py`)

## The VTOL with a camera, and the world

PX4's `standard_vtol` has no camera, so `world/standard_vtol_cam/` adds a down-looking camera (640x480, 2 Hz).
`world/baylands_vt14.sdf` is the Baylands park with a red car (430 m east, 20 m south) and a blue car to confuse the pilots.

```bash
cd ~/PX4-Autopilot
cp -r <this folder>/world/standard_vtol_cam Tools/simulation/gz/models/
cp -r <this folder>/world/red_car <this folder>/world/blue_car Tools/simulation/gz/models/
cp <this folder>/world/baylands_vt14.sdf Tools/simulation/gz/worlds/
make px4_sitl                       # once, if not built yet
cd build/px4_sitl_default/rootfs
PX4_SYS_AUTOSTART=4004 PX4_SIM_MODEL=gz_standard_vtol_cam PX4_GZ_WORLD=baylands_vt14 ../bin/px4 ../etc
```

Open QGroundControl: PX4 1.17 will not arm with no ground station connected.
For the video we set `param set VT_F_TR_OL_TM 8` in the PX4 shell (see episode 12).

## Run

```bash
pip install -r requirements.txt
cp .env.example .env               # then paste your keys (one is enough)
python 01_hover_or_plane.py plane  # or hover
python 02_vtol_agent.py claude
python 03_compare.py claude gemini
```

The camera code uses the Gazebo Python bindings (`gz.transport13`), which come with Gazebo Harmonic.

## What we measured (in the video)

- The same 450 m trip: 238 s as a multicopter, 103 s as a plane (8 s transition, 28 s to arrive).
- Claude: 9 tool calls, reported 20 m south, 430 m east: exactly the car. It came home as a multicopter (slow).
- Gemini: the switch to plane ended in a real quad-chute (PX4 v1.17 `isFrontTransitionTimeout`: after the open-loop
  time, airspeed must reach `VT_ARSP_BLEND`). Our first `to_plane` still answered "now a plane"; Gemini checked
  `get_status`, saw hover, and searched as a multicopter: 1 m off. `to_plane` now says when the switch failed.
- A photo taken with the nose 25° east of north misled a model by 16 m: `look()` now turns north first.
