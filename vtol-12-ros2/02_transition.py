import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data as QOS
from px4_msgs.msg import VehicleCommand, VehicleCommandAck, VehicleStatus, VtolVehicleStatus, VehicleLocalPosition

MC, FW = 3.0, 4.0                       # param1 of DO_VTOL_TRANSITION: the state we ask for
RESULT = {0: "ACCEPTED", 1: "TEMPORARILY REJECTED", 2: "DENIED", 4: "FAILED"}


class Transition(Node):
    def __init__(self):
        super().__init__("vtol_transition")
        self.cmd = self.create_publisher(VehicleCommand, "/fmu/in/vehicle_command", QOS)
        self.create_subscription(VehicleCommandAck, "/fmu/out/vehicle_command_ack", self.on_ack, QOS)
        self.create_subscription(VehicleStatus, "/fmu/out/vehicle_status_v1", self.on_status, QOS)
        self.create_subscription(VtolVehicleStatus, "/fmu/out/vtol_vehicle_status", self.on_vtol, QOS)
        self.create_subscription(VehicleLocalPosition, "/fmu/out/vehicle_local_position_v1", self.on_pos, QOS)
        self.nav, self.armed, self.vtol, self.alt, self.home_amsl, self.chute = 0, False, 0, 0.0, None, False
        self.step, self.t0, self.asked = "arm", 0.0, False
        self.create_timer(0.1, self.loop)

    def on_ack(self, msg):
        if msg.command == VehicleCommand.VEHICLE_CMD_DO_VTOL_TRANSITION and self.asked:
            self.asked = False
            self.get_logger().info(f"PX4 answers: {RESULT.get(msg.result, msg.result)}")

    def on_status(self, msg):
        self.nav, self.armed = msg.nav_state, msg.arming_state == VehicleStatus.ARMING_STATE_ARMED

    def on_vtol(self, msg):
        self.vtol, self.chute = msg.vehicle_vtol_state, msg.fixed_wing_system_failure

    def on_pos(self, msg):
        self.alt, self.home_amsl = -msg.z, msg.ref_alt

    def send(self, command, p1=0.0, p7=float("nan")):
        self.asked = True
        self.cmd.publish(VehicleCommand(command=command, param1=p1, param2=0.0, param5=float("nan"),
                                        param6=float("nan"), param7=p7, target_system=1, target_component=1,
                                        source_system=1, source_component=1, from_external=True,
                                        timestamp=self.get_clock().now().nanoseconds // 1000))

    def say(self, text, next_step):
        self.get_logger().info(text)
        self.step, self.t0 = next_step, self.get_clock().now().nanoseconds / 1e9

    def loop(self):
        self.t = self.get_clock().now().nanoseconds / 1e9 - self.t0
        if self.chute and self.step not in ("chute", "land"):
            self.say("QUAD-CHUTE: PX4 gave up the plane, it returns home as a quad", "chute")
        if self.step == "chute" and not self.armed:
            self.get_logger().info("Landed and disarmed")
            raise SystemExit
        if self.step == "arm" and self.t > 2 and self.home_amsl is not None:
            self.send(VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, 1.0)
            self.send(VehicleCommand.VEHICLE_CMD_NAV_TAKEOFF, p7=self.home_amsl + 60.0)
            self.say("Armed, taking off to 60 m", "climb")
        elif self.step == "climb" and self.alt > 30 and self.nav == VehicleStatus.NAVIGATION_STATE_AUTO_TAKEOFF:
            self.send(VehicleCommand.VEHICLE_CMD_DO_VTOL_TRANSITION, FW)
            self.say("Still in Takeoff mode, asking for fixed wing...", "wait_hold")
        elif self.step == "wait_hold" and self.nav == VehicleStatus.NAVIGATION_STATE_AUTO_LOITER:
            self.send(VehicleCommand.VEHICLE_CMD_DO_VTOL_TRANSITION, FW)
            self.say("Hold mode at 60 m, asking for fixed wing...", "to_fw")
        elif self.step == "to_fw" and self.vtol == VtolVehicleStatus.VEHICLE_VTOL_STATE_FW:
            self.say("Fixed wing! Circling for 40 s", "cruise")
        elif self.step == "cruise" and self.t > 40:
            self.send(VehicleCommand.VEHICLE_CMD_DO_VTOL_TRANSITION, MC)
            self.say("Asking for multicopter...", "to_mc")
        elif self.step == "to_mc" and self.vtol == VtolVehicleStatus.VEHICLE_VTOL_STATE_MC:
            self.send(VehicleCommand.VEHICLE_CMD_NAV_RETURN_TO_LAUNCH)
            self.say("Multicopter again. Return and land", "land")
        elif self.step == "land" and self.t > 5 and not self.armed:
            self.get_logger().info("Landed and disarmed")
            raise SystemExit


rclpy.init()
try:
    rclpy.spin(Transition())
except SystemExit:
    pass
