# Red car and blue car for the search mission

1. Copy `red_car` and `blue_car` to a folder on your Gazebo model path:
   `export GZ_SIM_RESOURCE_PATH=$GZ_SIM_RESOURCE_PATH:/path/to/this/world`
2. Copy `PX4-Autopilot/Tools/simulation/gz/worlds/baylands.sdf` to `baylands_ai.sdf`,
   change `<world name="baylands">` to `<world name="baylands_ai">`, and add these lines just before `</world>`:

```xml
<include><uri>model://red_car</uri><name>red_car</name><pose>22 38 0 0 0 0.6</pose></include>
<include><uri>model://blue_car</uri><name>blue_car</name><pose>-30 15 0 0 0 -0.3</pose></include>
```

Gazebo uses x = east and y = north, so the red car is 38 m north and 22 m east of home.

3. Start PX4 in that world:
   `PX4_GZ_WORLD=baylands_ai make px4_sitl gz_x500_mono_cam_down`

## Camera settings (important)

The PX4 `mono_cam` model sends 1280x960 photos 30 times per second. On our machine, Gazebo kept every frame
in memory (about 100 MB per second) until the computer froze. The AI only needs a photo now and then, so we use
a copy of `mono_cam` with `<width>640</width>`, `<height>480</height>` and `<update_rate>2</update_rate>`.
Put that copy in your model folder (first on `GZ_SIM_RESOURCE_PATH`) and watch the memory of `gz sim`.
