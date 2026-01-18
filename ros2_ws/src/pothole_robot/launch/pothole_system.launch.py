from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    pkg_share = get_package_share_directory("pothole_robot")
    cfg = os.path.join(pkg_share, "config")

    return LaunchDescription([
        Node(
            package="pothole_robot",
            executable="vision_node",
            name="pothole_vision",
            output="screen",
            parameters=[os.path.join(cfg, "vision.yaml")],
        ),
        Node(
            package="pothole_robot",
            executable="world_point_node",
            name="pothole_world_point",
            output="screen",
            parameters=[os.path.join(cfg, "geometry.yaml")],
        ),
        Node(
            package="pothole_robot",
            executable="store_node",
            name="pothole_store",
            output="screen",
            parameters=[os.path.join(cfg, "store.yaml")],
        ),
        Node(
            package="pothole_robot",
            executable="chase_node",
            name="pothole_chase",
            output="screen",
            parameters=[os.path.join(cfg, "chase.yaml")],
        ),
        Node(
            package="pothole_robot",
            executable="flask_server",
            name="pothole_flask",
            output="screen",
            parameters=[os.path.join(cfg, "flask.yaml")],
        ),
    ])
