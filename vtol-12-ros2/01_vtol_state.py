import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data as QOS
from px4_msgs.msg import VtolVehicleStatus, VehicleStatus, AirspeedValidated, VehicleLocalPosition

STATES = {1: "TRANSITION TO FW", 2: "TRANSITION TO MC", 3: "MULTICOPTER", 4: "FIXED WING"}


class VtolWatch(Node):
    def __init__(self):
        super().__init__("vtol_watch")
        self.state, self.kind, self.air, self.alt = "?", 0, 0.0, 0.0
        self.create_subscription(VtolVehicleStatus, "/fmu/out/vtol_vehicle_status", self.on_vtol, QOS)
        self.create_subscription(VehicleStatus, "/fmu/out/vehicle_status_v1", self.on_status, QOS)
        self.create_subscription(AirspeedValidated, "/fmu/out/airspeed_validated_v1", self.on_air, QOS)
        self.create_subscription(VehicleLocalPosition, "/fmu/out/vehicle_local_position_v1", self.on_pos, QOS)
        self.create_timer(1.0, self.report)

    def on_vtol(self, msg):
        self.state = STATES.get(msg.vehicle_vtol_state, "?")

    def on_status(self, msg):
        self.kind = msg.vehicle_type          # 1 = rotary wing, 2 = fixed wing

    def on_air(self, msg):
        self.air = msg.calibrated_airspeed_m_s

    def on_pos(self, msg):
        self.alt = -msg.z                     # NED: z points down

    def report(self):
        self.get_logger().info(f"{self.state:16}  type {self.kind}  air {self.air:4.1f}  alt {self.alt:5.1f}")


rclpy.init()
rclpy.spin(VtolWatch())
