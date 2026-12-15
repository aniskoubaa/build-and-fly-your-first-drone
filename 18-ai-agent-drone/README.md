# An AI agent flies a drone: Claude vs GPT vs Gemini

Code for the video of the series **Build & Fly Your First Drone**.
An AI model gets one sentence ("find the red car") and flies a PX4 drone in Gazebo by itself:
it plans, calls tools, looks through the camera, and decides again.
A plain-code safety layer checks every command before it reaches the drone.

Seven small steps, each one adds one idea:

| File | What you learn |
|---|---|
| `01_fly_with_code.py` | Fly with plain Python (MAVSDK): take off, fly to a point, take a photo, come home. No AI. |
| `02_ask_the_model.py` | Ask Claude, GPT and Gemini to plan a mission. They plan well, but they have no hands. |
| `03_tools.py` | Give the model hands: tools. The model asks for a tool, **our code** runs it. |
| `04_agent_loop.py` | The agent loop: think, act, observe, repeat. The model flies a square by itself. |
| `05_safety.py` | A safety layer (height limit, fence, battery) that the AI cannot talk its way around. |
| `06_look.py` | Give the agent eyes: the camera photo goes to the model (a vision-language model). |
| `07_compare.py` | The same search mission with three AI pilots, and a scoreboard. |

Helper files: `drone_tools.py` (the tools), `agent.py` (the loop), `models.py`
(one small interface for the three AI companies), `camera.py` (one photo from Gazebo).

## What you need

- PX4 v1.17 SITL with Gazebo Harmonic, the drone `gz_x500_mono_cam_down` (a camera looking down)
- Python 3.10+
- API keys for the models you want to try (one is enough: Anthropic, OpenAI or Google)

## Setup

```bash
# 1. Start the simulator (in your PX4-Autopilot folder)
make px4_sitl gz_x500_mono_cam_down

# 2. Install the Python packages
pip install -r requirements.txt

# 3. Add your keys
cp .env.example .env      # then paste your keys in .env
```

The camera code uses the Gazebo Python bindings (`gz.transport13`), which come with Gazebo Harmonic.

## Run

```bash
python 01_fly_with_code.py
python 02_ask_the_model.py
python 04_agent_loop.py claude      # or gpt, or gemini
python 07_compare.py
```

To use another model version, change one line in `MODELS` in `models.py`.

## The red car

The search mission in step 7 needs something to find. In the video we added a red car
(and a blue one to confuse the pilots) to the Baylands world. The two car models and the
world line are in the `world/` folder.

## Safety

This is a simulator. An AI model must never fly a real drone without a human pilot ready to take over,
and without hard limits in plain code, like `05_safety.py`.
