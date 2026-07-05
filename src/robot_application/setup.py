from setuptools import find_packages, setup

package_name = 'robot_application'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ysy',
    maintainer_email='ysy@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "init_robot_pose=robot_application.init_robot_pose:main",
            "get_robot_pose=robot_application.get_robot_pose:main",
            "nav_to_pose=robot_application.nav_to_pose:main",
            "waypoint_flollower=robot_application.waypoint_flollower:main",
            "yolo_detector=robot_application.yolo_detector:main",

        ],
    },
)
