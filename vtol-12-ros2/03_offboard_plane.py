import math
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data as QOS
from px4_msgs.msg import (OffboardControlMode, TrajectorySetpoint, VehicleCommand, VehicleStatus,
                          VtolVehicleStatus, VehicleLocalPosition)

ALT = 50.0
ROUTE = [(0.0, 400.0), (250.0, 600.0), (0.0, 750.0)]   # waypoints, metres (north, east) from home
HOME = (0.0, 0.0)
REACHED = 60.0                                        # a plane cannot stop: "reached" means within 60 m
BACK = 150.0                                          # start the back transition 150 m before home
NAN3 = [float("nan")] * 3                             # "not used": a Python message starts at 0.0, and for a plane
                                                      # a zero velocity is an order, not "nothing"


class OffboardPlane(Node):
    def __init__(self):
        super().__init__("offboard_plane")
        self.mode_pub = self.create_publisher(OffboardControlMode, "/fmu/in/offboard_control_mode", QOS)
        self.sp_pub = self.create_publisher(TrajectorySetpoint, "/fmu/in/trajectory_setpoint", QOS)
        self.cmd_pub = self.create_publisher(VehicleCommand, "/fmu/in/vehicle_command", QOS)
        self.create_subscription(VehicleStatus, "/fmu/out/vehicle_status_v1", self.on_status, QOS)
        self.create_subscription(VtolVehicleStatus, "/fmu/out/vtol_vehicle_status", self.on_vtol, QOS)
        self.create_subscription(VehicleLocalPosition, "/fmu/out/vehicle_local_position_v1", self.on_pos, QOS)
        self.pos, self.vtol, self.armed = (0.0, 0.0, 0.0), 0, False
        self.target, self.wp, self.step, self.ticks = HOME, 0, "start", 0
        first = ROUTE[0]
        self.yaw = math.atan2(first[1], first[0])          # nose towards the first waypoint before the transition
        self.create_timer(0.1, self.loop)

    def on_status(self, msg):
        self.armed = msg.arming_state == VehicleStatus.ARMING_STATE_ARMED

    def on_vtol(self, msg):
        self.vtol = msg.vehicle_vtol_state

    def on_pos(self, msg):
        self.pos = (msg.x, msg.y, -msg.z)                  # north, east, altitude

    def command(self, command, p1=0.0, p2=0.0):
        self.cmd_pub.publish(VehicleCommand(command=command, param1=p1, param2=p2, target_system=1,
                                            target_component=1, source_system=1, source_component=1,
                                            from_external=True, timestamp=self.get_clock().now().nanoseconds // 1000))

    def distance(self, point):
        return math.dist(self.pos[:2], point)

    def loop(self):
        now = self.get_clock().now().nanoseconds // 1000
        north, east = self.target
        if self.step != "land":                                # Land mode flies itself: stop the stream
            self.mode_pub.publish(OffboardControlMode(position=True, timestamp=now))
            self.sp_pub.publish(TrajectorySetpoint(position=[north, east, -ALT], velocity=NAN3, acceleration=NAN3,
                                                   yaw=self.yaw, timestamp=now))
        self.ticks += 1

        if self.step == "start" and self.ticks == 10:          # setpoints flow first, then Offboard + arm
            self.command(VehicleCommand.VEHICLE_CMD_DO_SET_MODE, 1.0, 6.0)
            self.command(VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, 1.0)
            self.get_logger().info("Offboard mode, armed, climbing to 50 m")
            self.step = "climb"
        elif self.step == "climb" and self.pos[2] > ALT - 2:
            self.command(VehicleCommand.VEHICLE_CMD_DO_VTOL_TRANSITION, 4.0)
            self.target = ROUTE[0]
            self.get_logger().info("Transition to fixed wing, towards waypoint 1")
            self.step = "plane"
        elif self.step == "plane" and self.distance(self.target) < REACHED:
            self.wp += 1
            self.yaw = float("nan")                            # the plane points where it flies
            if self.wp < len(ROUTE):
                self.target = ROUTE[self.wp]
                self.get_logger().info(f"Waypoint {self.wp} reached, going to waypoint {self.wp + 1}")
            else:
                self.target = HOME
                self.get_logger().info(f"Waypoint {self.wp} reached, going home")
                self.step = "home"
        elif self.step == "home" and self.distance(HOME) < BACK:
            self.command(VehicleCommand.VEHICLE_CMD_DO_VTOL_TRANSITION, 3.0)
            self.get_logger().info("150 m from home: transition to multicopter")
            self.step = "hover"
        elif self.step == "hover" and self.vtol == VtolVehicleStatus.VEHICLE_VTOL_STATE_MC and self.distance(HOME) < 2:
            self.command(VehicleCommand.VEHICLE_CMD_NAV_LAND)
            self.get_logger().info("Above home: land")
            self.step = "land"
        elif self.step == "land" and not self.armed:
            self.get_logger().info("Landed and disarmed")
            raise SystemExit


rclpy.init()
try:
    rclpy.spin(OffboardPlane())
except SystemExit:
    pass
