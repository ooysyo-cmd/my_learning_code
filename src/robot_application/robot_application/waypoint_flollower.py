from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator
import rclpy


def main():
    rclpy.init()
    nav = BasicNavigator()
    nav.waitUntilNav2Active()

   
    init_pose = PoseStamped()
    init_pose.header.frame_id = 'map'
    init_pose.header.stamp = nav.get_clock().now().to_msg()
    init_pose.pose.orientation.w = 1.0
    nav.setInitialPose(init_pose)

    
    waypoints = []
    targets = [(0.0, 3.0), (3.0, 3.0), (3.0, 0.0)]  

    for x, y in targets:
        wp = PoseStamped()
        wp.header.frame_id = 'map'
        wp.header.stamp = nav.get_clock().now().to_msg()
        wp.pose.position.x = x
        wp.pose.position.y = y
        wp.pose.orientation.w = 1.0
        waypoints.append(wp)

   
    nav.goThroughPoses(waypoints)

   
    while not nav.isTaskComplete():
        feedback = nav.getFeedback()
        if feedback:  # 反馈可能还没收到，先判空
            nav.get_logger().info(
                f'剩余路点数: {feedback.number_of_poses_remaining}, '
                f'剩余距离: {feedback.distance_remaining:.2f}m'
            )

    result = nav.getResult()
    nav.get_logger().info(f'导航结果: {result}')
    rclpy.shutdown()