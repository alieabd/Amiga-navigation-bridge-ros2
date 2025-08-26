import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'amiga_track_follower'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('configs/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='user',
    maintainer_email='user@example.com',
    description='A ROS 2 wrapper for the Amiga track follower.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'track_follower_node = amiga_track_follower.track_follower_node:main',
            'simple = amiga_track_follower.simple:main',
            'go_to = amiga_track_follower.go_to:main',
        ],
    },
)