#!/usr/bin/env python3

# ROS 2 node wrapper adapted for interactive goal setting.

from __future__ import annotations

import asyncio
import threading
from pathlib import Path

# Farm-NG core libraries
from farm_ng.core.event_client import EventClient
from farm_ng.core.event_service_pb2 import EventServiceConfig
from farm_ng.core.events_file_reader import proto_from_json_file
from farm_ng.core.lie_pb2 import Isometry3F64, Rotation3F64
from farm_ng.core.pose_pb2 import Pose


# ROS 2 libraries
import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node


class InteractiveGoToGoalNode(Node):
    """
    A ROS 2 node that commands a robot to a specific goal pose received from a topic.
    """

    def __init__(self, loop: asyncio.AbstractEventLoop):
        """
        Initializes the node, declares parameters, and creates a subscriber for goal poses.
        """
        super().__init__('interactive_go_to_goal_node')
        self.loop = loop

        # Declare and get the path to the farm-ng service configuration file.
        self.declare_parameter('service_config_path', '')
        service_config_str = self.get_parameter('service_config_path').get_parameter_value().string_value

        if not service_config_str:
            self.get_logger().fatal("Parameter 'service_config_path' must be set.")
            rclpy.shutdown()
            exit(1)

        # Load the service configuration from the provided JSON file.
        self.service_config_path = Path(service_config_str)
        self.service_config: EventServiceConfig = proto_from_json_file(
            self.service_config_path, EventServiceConfig()
        )
        self.get_logger().info(f"Using service config: {self.service_config_path}")

        # Create a subscription to the /goal_pose topic.
        self.subscription = self.create_subscription(
            PoseStamped,
            '/goal_pose',
            self.goal_callback,
            10
        )
        self.get_logger().info('Listening for goal commands on /goal_pose topic.')
        self.get_logger().info('You can send a goal using the `ros2 topic pub` command.')

    def goal_callback(self, msg: PoseStamped):
        """
        Callback function that is triggered when a new goal is received on the /goal_pose topic.
        """
        self.get_logger().info(
            f'Received new goal in frame "{msg.header.frame_id}":\n'
            f'Position    (x, y, z): ({msg.pose.position.x:.2f}, {msg.pose.position.y:.2f}, {msg.pose.position.z:.2f})\n'
            f'Orientation (w, x, y, z): ({msg.pose.orientation.w:.2f}, {msg.pose.orientation.x:.2f}, {msg.pose.orientation.y:.2f}, {msg.pose.orientation.z:.2f})'
        )


        goal_pose_proto = Pose(
            a_from_b=Isometry3F64(
                translation={
                    "x": msg.pose.position.x,
                    "y": msg.pose.position.y,
                    "z": msg.pose.position.z,
                },
                rotation=Rotation3F64(
                    unit_quaternion={
                        "real": msg.pose.orientation.w,
                        "imag": {
                            "x": msg.pose.orientation.x,
                            "y": msg.pose.orientation.y,
                            "z": msg.pose.orientation.z,
                        },
                    }
                ),
            ),
            frame_a="world",
            frame_b="goal",
        )

        # Safely schedule the async `_go_to_goal` function to run on the asyncio event loop.
        asyncio.run_coroutine_threadsafe(self._go_to_goal(goal_pose_proto), self.loop)

    async def _go_to_goal(self, goal_pose: Pose) -> None:
        """
        Sends the specified goal pose to the /go_to_goal endpoint of the track follower service.
        """
        self.get_logger().info("Connecting to service to send goal...")
        try:
            client = EventClient(self.service_config)
            await client.request_reply("/go_to_goal", goal_pose)
            self.get_logger().info("Successfully sent go_to_goal command to service.")
        except Exception as e:
            self.get_logger().error(f"Failed to send goal to service: {e}")


def main(args=None):
    """
    The main entry point for the ROS 2 node.
    """
    rclpy.init(args=args)
    
    loop = asyncio.get_event_loop()
    node = None
    try:
        node = InteractiveGoToGoalNode(loop)

        spinner_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
        spinner_thread.start()

        loop.run_forever()

    except KeyboardInterrupt:
        if node:
            node.get_logger().info("Program interrupted by user.")
    except Exception as e:
        if node:
            node.get_logger().fatal(f"An unhandled exception occurred: {e}")
    finally:
        if node:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
        if loop.is_running():
            loop.stop()


if __name__ == "__main__":
    main()
