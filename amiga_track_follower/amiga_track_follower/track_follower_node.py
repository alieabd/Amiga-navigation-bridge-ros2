#!/usr/bin/env python3

# ROS 2 node wrapper adapted to include interactive pause/resume functionality.

from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from farm_ng.core.event_client import EventClient
from farm_ng.core.event_service_pb2 import EventServiceConfig
from farm_ng.core.events_file_reader import proto_from_json_file
from farm_ng.track.track_pb2 import Track
from farm_ng.track.track_pb2 import TrackFollowerState
from farm_ng.track.track_pb2 import TrackFollowRequest
from farm_ng.track.track_pb2 import TrackStatusEnum
from google.protobuf.empty_pb2 import Empty

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class InteractiveTrackFollowerNode(Node):
    """
    A ROS 2 node that follows a track and can be paused or resumed
    via commands on a ROS topic.
    """

    def __init__(self, loop: asyncio.AbstractEventLoop):
        """Initialize the node, declare parameters, and create a subscriber."""
        super().__init__('interactive_track_follower_node')
        self.loop = loop

        # Declare and get parameters for file paths
        self.declare_parameter('service_config_path', '')
        self.declare_parameter('track_path', '')
        service_config_str = self.get_parameter('service_config_path').get_parameter_value().string_value
        track_path_str = self.get_parameter('track_path').get_parameter_value().string_value

        if not service_config_str or not track_path_str:
            self.get_logger().fatal("Parameters 'service_config_path' and 'track_path' must be set.")
            rclpy.shutdown()
            exit(1)

        # Load farm-ng service configuration and the track to follow
        self.service_config_path = Path(service_config_str)
        self.track_path = Path(track_path_str)
        self.service_config: EventServiceConfig = proto_from_json_file(self.service_config_path, EventServiceConfig())
        self.track: Track = proto_from_json_file(self.track_path, Track())
        
        self.get_logger().info(f"Using service config: {self.service_config_path}")
        self.get_logger().info(f"Using track file: {self.track_path}")

        # Create a subscription to receive pause/resume commands
        self.subscription = self.create_subscription(
            String,
            '/track_follower_command',
            self.command_callback,
            10)
        self.get_logger().info('Listening for commands on /track_follower_command topic.')

    def command_callback(self, msg: String):
        """Callback function for the command topic."""
        command = msg.data.lower()
        if command == 'pause':
            self.get_logger().info('PAUSE command received. Sending to service...')
            # Safely schedule the async pause function to run on the asyncio event loop
            asyncio.run_coroutine_threadsafe(self._pause(), self.loop)
        elif command == 'resume':
            self.get_logger().info('RESUME command received. Sending to service...')
            # Safely schedule the async resume function to run on the asyncio event loop
            asyncio.run_coroutine_threadsafe(self._resume(), self.loop)
        else:
            self.get_logger().warn(f'Received unknown command: "{msg.data}". Ignoring.')

    async def _set_track(self) -> None:
        """Set the track for the track_follower service."""
        self.get_logger().info(f"Setting track with {len(self.track.waypoints)} waypoints...")
        await EventClient(self.service_config).request_reply("/set_track", TrackFollowRequest(track=self.track))
        self.get_logger().info("Track has been set.")

    async def _start(self) -> None:
        """Command the service to start following the track."""
        self.get_logger().info("Sending request to start following the track...")
        await EventClient(self.service_config).request_reply("/start", Empty())
        self.get_logger().info("Start command sent.")

    async def _pause(self) -> None:
        """Command the service to pause following the track."""
        await EventClient(self.service_config).request_reply("/pause", Empty())
        self.get_logger().info("Pause command sent to service.")

    async def _resume(self) -> None:
        """Command the service to resume following the track."""
        await EventClient(self.service_config).request_reply("/resume", Empty())
        self.get_logger().info("Resume command sent to service.")

    async def _monitor_state(self) -> None:
        """Stream and log the robot's state and progress."""
        self.get_logger().info("Monitoring track_follower state...")
        client = EventClient(self.service_config)
        subscription_key = self.service_config.subscriptions[0]

        async for event, message in client.subscribe(subscription_key, decode=True):
            if not isinstance(message, TrackFollowerState):
                continue

            progress = message.progress
            self.get_logger().info(
                f"Progress: Waypoint {progress.closest_waypoint_index}/{progress.track_size-1} | "
                f"Status: {TrackStatusEnum.Name(message.status.track_status)}"
            )

            if message.status.track_status in [5, 6, 7, 8]:  # COMPLETE, FAILED, ABORTED, CANCELLED
                self.get_logger().info("Track following has concluded.")
                break
    
    async def run_main_sequence(self) -> None:
        """The main asynchronous logic for the node."""
        if not self.track.waypoints:
            self.get_logger().error("Track file is empty or invalid. Cannot start.")
            return

        await self._set_track()
        await asyncio.sleep(1)
        await self._start()
        await self._monitor_state()


def main(args=None):
    """The main entry point for the ROS 2 node."""
    rclpy.init(args=args)
    loop = asyncio.get_event_loop()
    node = None
    try:
        node = InteractiveTrackFollowerNode(loop)
        
        # Run rclpy.spin in a separate thread to handle callbacks
        spinner_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
        spinner_thread.start()

        # Run the main asyncio logic in the main thread
        loop.run_until_complete(node.run_main_sequence())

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


if __name__ == "__main__":
    main()
