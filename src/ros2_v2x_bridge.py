#!/usr/bin/env python3
import socket
import struct
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional, Tuple

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from CAVmessages import J2735_decode


class MsgType(IntEnum):
    MAP = 18
    SPAT = 19
    BSM = 20


@dataclass
class V2XHeader:
    magic: int
    version: int
    header_len: int
    msg_type: int
    payload_len: int
    timestamp_ms: int
    psid: int
    channel: int
    src_mac: bytes
    reserved: int


class V2XRos2Bridge(Node):
    """ROS 2 bridge: UDP V2X binary packet -> decoded J2735 JSON topics."""

    MAGIC = 0x56325831  # "V2X1"
    VERSION = 1
    HEADER_SIZE = 32
    HEADER_STRUCT = struct.Struct(">IHHHHQIB6sB")

    def __init__(self) -> None:
        super().__init__("v2x_ros2_bridge")

        self.declare_parameter("host", "0.0.0.0")
        self.declare_parameter("port", 7777)
        self.declare_parameter("buffer_size", 8192)

        host = str(self.get_parameter("host").value)
        port = int(self.get_parameter("port").value)
        self.buffer_size = int(self.get_parameter("buffer_size").value)

        self.pub_bsm = self.create_publisher(String, "/v2x/bsm", 10)
        self.pub_spat = self.create_publisher(String, "/v2x/spat", 10)
        self.pub_map = self.create_publisher(String, "/v2x/map", 10)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((host, port))
        self.sock.settimeout(0.2)

        self.rx_count = 0
        self.ok_count = 0

        self.timer = self.create_timer(0.01, self._poll_udp)

        self.get_logger().info(f"Listening UDP on {host}:{port}")
        self.get_logger().info("Publishing decoded JSON to /v2x/bsm, /v2x/spat, /v2x/map")

    def destroy_node(self):
        try:
            self.sock.close()
        except Exception:
            pass
        return super().destroy_node()

    def _poll_udp(self) -> None:
        try:
            data, addr = self.sock.recvfrom(self.buffer_size)
        except socket.timeout:
            return
        except Exception as exc:
            self.get_logger().error(f"UDP receive error: {exc}")
            return

        self.rx_count += 1

        header, payload, err = self._parse_and_validate_packet(data)
        if err:
            self.get_logger().warn(f"Drop packet #{self.rx_count} from {addr}: {err}")
            return

        try:
            decoded = J2735_decode(payload.hex(), save=False)
            json_payload = decoded.json
        except Exception as exc:
            self.get_logger().warn(f"J2735 decode failed for packet #{self.rx_count}: {exc}")
            return

        msg = String()
        msg.data = json_payload

        if header.msg_type == MsgType.BSM:
            self.pub_bsm.publish(msg)
            topic = "/v2x/bsm"
        elif header.msg_type == MsgType.SPAT:
            self.pub_spat.publish(msg)
            topic = "/v2x/spat"
        elif header.msg_type == MsgType.MAP:
            self.pub_map.publish(msg)
            topic = "/v2x/map"
        else:
            self.get_logger().warn(f"Unsupported msg_type={header.msg_type} on packet #{self.rx_count}")
            return

        self.ok_count += 1
        self.get_logger().info(
            f"Published packet #{self.rx_count} (ok={self.ok_count}) type={header.msg_type.name} "
            f"payload_len={header.payload_len} topic={topic}"
        )

    def _parse_and_validate_packet(self, data: bytes) -> Tuple[Optional[V2XHeader], Optional[bytes], Optional[str]]:
        if len(data) < self.HEADER_SIZE:
            return None, None, f"packet too short: {len(data)} < {self.HEADER_SIZE}"

        try:
            fields = self.HEADER_STRUCT.unpack(data[: self.HEADER_SIZE])
        except struct.error as exc:
            return None, None, f"header unpack failed: {exc}"

        header = V2XHeader(*fields)

        if header.magic != self.MAGIC:
            return None, None, f"bad magic 0x{header.magic:08x}, expected 0x{self.MAGIC:08x}"

        if header.version != self.VERSION:
            return None, None, f"bad version {header.version}, expected {self.VERSION}"

        if header.header_len != self.HEADER_SIZE:
            return None, None, f"bad header_len {header.header_len}, expected {self.HEADER_SIZE}"

        if header.payload_len < 0:
            return None, None, "negative payload length"

        expected_total = header.header_len + header.payload_len
        if len(data) != expected_total:
            return None, None, f"payload length mismatch: got {len(data)} total, expected {expected_total}"

        if header.msg_type not in (MsgType.MAP, MsgType.SPAT, MsgType.BSM):
            return None, None, f"unsupported msg_type {header.msg_type}"

        # Convert msg_type int to enum for later use
        header.msg_type = MsgType(header.msg_type)

        payload = data[header.header_len:expected_total]
        return header, payload, None


def main(args=None) -> None:
    rclpy.init(args=args)
    node = V2XRos2Bridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
