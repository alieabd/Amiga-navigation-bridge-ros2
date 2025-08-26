#!/usr/bin/env python3

# ROS 2 node wrapper created from user-provided code.

from __future__ import annotations

import asyncio
from pathlib import Path

# Farm-NG core libraries
from farm_ng.core.event_client import EventClient
from farm_ng.core.event_service_pb2 import EventServiceConfig
from farm_ng.core.events_file_reader import proto_from_json_file
from farm_ng.track.track_pb2 import Track
from farm_ng.track.track_pb2 import TrackFollowerState
from farm_ng.track.track_pb2 import TrackFollowRequest
from google.protobuf.empty_pb2 import Empty

# ROS 2 libraries
import rclpy
from rclpy.node import Node


class TrackFollowerNode(Node):
    """A ROS 2 node to run the farm-ng track follower example."""

    def __init__(self):
        """Initialize the node and declare parameters."""
        super().__init__('track_follower_node')

        # Declare parameters for the file paths
        self.declare_parameter('service_config_path', '')
        self.declare_parameter('track_path', '')

        # Get parameter values
        service_config_str = self.get_parameter('service_config_path').get_parameter_value().string_value
        track_path_str = self.get_parameter('track_path').get_parameter_value().string_value

        if not service_config_str or not track_path_str:
            self.get_logger().error("Parameters 'service_config_path' and 'track_path' must be set.")
            # Prevent the node from running further if params are missing
            # A more robust way would be to raise an exception caught in main
            exit(1)

        self.service_config_path = Path(service_config_str)
        self.track_path = Path(track_path_str)
        
        self.get_logger().info(f"Using service config: {self.service_config_path}")
        self.get_logger().info(f"Using track file: {self.track_path}")


    async def _set_track(self, service_config: EventServiceConfig, track: Track) -> None:
        """Set the track of the track_follower."""
        self.get_logger().info(f"Setting track:\n{track}")
        await EventClient(service_config).request_reply("/set_track", TrackFollowRequest(track=track))

    async def _start(self, service_config: EventServiceConfig) -> None:
        """Tell the service to start following the track."""
        self.get_logger().info("Sending request to start following the track...")
        await EventClient(service_config).request_reply("/start", Empty())

    async def _main_task(self) -> None:
        """The main logic task: sets the track and starts the follower."""
        service_config: EventServiceConfig = proto_from_json_file(self.service_config_path, EventServiceConfig())
        track: Track = proto_from_json_file(self.track_path, Track())
        
        await self._set_track(service_config, track)
        await self._start(service_config)

    async def _stream_track_state(self) -> None:
        """Streams and logs the state of the track follower."""
        await asyncio.sleep(10)  # Brief wait to allow the follower to start
        self.get_logger().info("Streaming track_follower state...")

        config: EventServiceConfig = proto_from_json_file(self.service_config_path, EventServiceConfig())
        client = EventClient(config)
        
        self.get_logger().info(f"Attempting to subscribe to stream: {config.subscriptions[0]}")


        message: TrackFollowerState
        self.get_logger().info("before getting stuck\n")
        async for event, message in client.subscribe(config.subscriptions[0], decode=True):
            self.get_logger().info("###################\n" + str(message))

    async def run_tasks(self) -> None:
        """Runs the main logic and state streaming concurrently."""
        main_logic_task = asyncio.create_task(self._main_task())
        stream_state_task = asyncio.create_task(self._stream_track_state())
        
        # This will run until one of the tasks finishes or an exception occurs
        await asyncio.gather(main_logic_task, stream_state_task)


def main(args=None):
    """The main entry point for the ROS 2 node."""
    rclpy.init(args=args)
    node = None
    try:
        node = TrackFollowerNode()
        asyncio.run(node.run_tasks())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        if node:
            node.get_logger().error(f"An unhandled exception occurred: {e}")
    finally:
        if node:
            node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()