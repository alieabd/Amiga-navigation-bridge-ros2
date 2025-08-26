# Amiga ROS2 Bridge

## IP

- **ethernet**: 10.95.76.1
- **internet**: Tailscale

## Record Track
use track recorder example provided by Farm-Ng Amiga([link](https://github.com/farm-ng/farm-ng-amiga/tree/main/py/examples/track_recorder)):
```bash
cd ~/PATH_TO_EXAMPLES/track_recorder && python3 main.py --service-config service_config.json --track-name my_recorded_track
```

## Python Track Follower (Amiga Python Examples)
How track follower example works([link](https://github.com/farm-ng/farm-ng-amiga/tree/main/py/examples/track_follower)):
```bash
cd ~/PATH_TO_EXAMPLES/track_follower && python3 main.py --service-config service_config.json --track my_recorded_track.json
```

## Follow Recorded Track (ROS2)
just a simple wrapper on top of their track_follower example.

run inside the container:
```bash
make bash
```
then:

```bash
ros2 run amiga_track_follower simple --ros-args   -p service_config_path:='/amiga-ros2-bridge/amiga_track_follower/configs/service_config.json'   -p track_path:='/amiga-ros2-bridge/amiga_track_follower/tracks/my_recorded_track.json'
```

if you want to build from scratch:
```bash
rm -rf build/ install/ log/ && colcon build && ros2 run amiga_track_follower simple --ros-args   -p service_config_path:='/amiga-ros2-bridge/amiga_track_follower/configs/service_config.json'   -p track_path:='/amiga-ros2-bridge/amiga_track_follower/tracks/my_recorded_track.json'
```


## Track Following with Stoppings

### Run The Node

```bash
ros2 run amiga_track_follower track_follower_node --ros-args   -p service_config_path:='/amiga-ros2-bridge/amiga_track_follower/configs/service_config.json'   -p track_path:='/amiga-ros2-bridge/amiga_track_follower/tracks/my_recorded_track.json'
```

### STOP

```bash
ros2 topic pub /track_follower_command std_msgs/msg/String "data: 'pause'" --once
```

### RESUME

```bash
ros2 topic pub /track_follower_command std_msgs/msg/String "data: 'resume'" --once
```

## Going To a Specific Goal

### Run the Node

```bash
ros2 run amiga_track_follower go_to
```

### PUBLISH GOAL

```bash
ros2 topic pub --once /goal_pose geometry_msgs/msg/PoseStamped '{

    header: {

        stamp: {sec: 0, nanosec: 0},

        frame_id: "world"

    },

    pose: {

        position: {x: 3.0, y: 1.5, z: 0.0},

        orientation: {w: 1.0, x: 0.0, y: 0.0, z: 0.0}

    }

}'
```
