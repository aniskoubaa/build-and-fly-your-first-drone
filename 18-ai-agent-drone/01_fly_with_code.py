"""Step 1: fly the drone with plain code, no AI.

We decide every step ourselves: take off, fly to a point, take a photo, come home.
This is the baseline. In the next steps an AI model will choose these steps for us.
"""
from drone_tools import Drone

drone = Drone()
print(drone.get_status())

print(drone.takeoff(20))
print(drone.fly_to(north=38, east=22, height=20))

text, photo = drone.look()
open("photo.jpg", "wb").write(photo)
print(text, "Saved photo.jpg")

print(drone.return_home())
