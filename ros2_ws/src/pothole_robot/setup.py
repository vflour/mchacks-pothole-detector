from setuptools import setup
from glob import glob
import os

package_name = 'pothole_robot'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),

        # install launch + config
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    entry_points={
        'console_scripts': [
            'vision_node = pothole_robot.vision_node:main',
            'world_point_node = pothole_robot.world_point_node:main',
            'store_node = pothole_robot.store_node:main',
            'chase_node = pothole_robot.chase_node:main',
            'flask_server = pothole_robot.flask_server:main',
        ],
    },
)
