#!/usr/bin/env python3
"""
仿真环境 YOLO 目标检测节点

运行方式（使用 YOLO 虚拟环境的 Python）:
  source install/setup.bash
  ~/YOLO/yolov8_env/bin/python3 robot_application/yolo_detector.py

  或者直接 ros2 run（需要先在系统 Python 装 ultralytics）:
  ros2 run robot_application yolo_detector
"""

import time

import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

from ultralytics import YOLO


class YoloDetector(Node):
    """订阅仿真相机图像，运行 YOLO 检测，发布标注图像和检测结果"""

    def __init__(self):
        super().__init__("yolo_detector")
        self.bridge = CvBridge()

        # 加载模型 (首次运行会自动下载 yolov8n.pt)
        self.get_logger().info("加载 YOLO 模型...")
        self.model = YOLO("yolov8n.pt")
        self.get_logger().info("模型加载完成")

        # 订阅仿真相机
        self.create_subscription(
            Image, "/camera_sensor/image_raw", self.image_callback, 10
        )

        # 发布标注后的图像 (给 Rviz 看)
        self.annotated_pub = self.create_publisher(
            Image, "/yolo/annotated_image", 10
        )

        # 性能统计
        self.frame_count = 0
        self.last_log = time.time()
        self.last_frame = None

        self.get_logger().info("YOLO 检测器已启动，等待图像...")

    def image_callback(self, msg: Image):
        """收到图像 → 检测 → 发布结果"""
        cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")

        # YOLO 推理
        t0 = time.time()
        results = self.model(cv_image, conf=0.5, verbose=False, imgsz=640)

        # 画框
        annotated = results[0].plot()
        elapsed = time.time() - t0

        # 发布标注图像
        annotated_msg = self.bridge.cv2_to_imgmsg(annotated, "bgr8")
        annotated_msg.header = msg.header
        self.annotated_pub.publish(annotated_msg)

        # 统计
        self.frame_count += 1
        boxes = len(results[0].boxes) if results[0].boxes is not None else 0

        if time.time() - self.last_log > 2:
            fps = self.frame_count / (time.time() - self.last_log)
            self.get_logger().info(
                f"帧 #{self.frame_count} | "
                f"{elapsed * 1000:.0f}ms | "
                f"检测到 {boxes} 个目标 | "
                f"~{fps:.1f} FPS"
            )
            self.frame_count = 0
            self.last_log = time.time()

            # 打印检测到的物体类别
            if boxes > 0:
                names = results[0].names
                for box in results[0].boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    self.get_logger().info(f"  {names[cls_id]} ({conf:.1%})")


def main():
    rclpy.init()
    node = YoloDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
