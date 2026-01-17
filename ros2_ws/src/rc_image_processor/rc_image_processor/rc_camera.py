import rclpy
from rclpy.node import Node

from std_msgs.msg import String
import os, base64

class CameraLoader():
    def __init__(self):
        path = os.path.join('example.jpg')
        print(path)
        try:
            with open(path, 'rb') as f:
                self.image_b64 = base64.b64encode(f.read()).decode('utf-8')
        except FileNotFoundError:
            self.image_b64 = ""

    def get_camera_frame(self):
        return self.image_b64

class CameraPublisher(Node):
    
    def __init__(self):
        
        super().__init__('image_publisher')
        self.image_loader = CameraLoader()
        self.publisher_ = self.create_publisher(String, 'camera_topic', 10)


        timer_period = 0.5  # seconds
        self.i = 0
        self.timer = self.create_timer(timer_period, self.send_test_jpeg)

    def send_test_jpeg(self):

        msg = String()
        msg.data = self.image_loader.get_camera_frame()
        self.publisher_.publish(msg)
        self.get_logger().info('Publishing image frame, frame #%d' % self.i)
        self.i += 1

def main(args=None):
    rclpy.init(args=args)

    camera_publisher = CameraPublisher()

    rclpy.spin(camera_publisher)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    camera_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()