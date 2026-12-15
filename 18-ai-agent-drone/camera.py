"""Take one photo with the drone's down-looking camera in Gazebo.

take_photo() returns a JPEG image (bytes) of the ground below the drone.
The top of the photo is the front of the drone, so when the drone faces north,
the top of the photo is north and the right side is east.
"""
import threading
import time

import cv2
import numpy as np
from gz.msgs10.image_pb2 import Image
from gz.transport13 import Node

TOPIC = "/world/baylands_ai/model/x500_mono_cam_down_0/link/camera_link/sensor/imager/image"
FIELD_OF_VIEW = 1.74  # radians, about 100 degrees across the width of the photo

_node = None
_frame = None
_lock = threading.Lock()


def _on_image(msg):
    global _frame
    with _lock:
        _frame = (time.time(), msg)


def take_photo(width=640):
    global _node
    if _node is None:
        _node = Node()
        _node.subscribe(Image, TOPIC, _on_image)

    asked_at = time.time()
    for _ in range(50):  # wait for a frame taken after we asked (max 5 s)
        with _lock:
            frame = _frame
        if frame and frame[0] > asked_at:
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("No image from the camera")

    msg = frame[1]
    pixels = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.width, 3)
    pixels = cv2.cvtColor(pixels, cv2.COLOR_RGB2BGR)
    height = int(msg.height * width / msg.width)
    pixels = cv2.resize(pixels, (width, height))
    return cv2.imencode(".jpg", pixels, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()


if __name__ == "__main__":
    open("photo.jpg", "wb").write(take_photo())
    print("Saved photo.jpg")
