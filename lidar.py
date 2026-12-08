#!/usr/bin/env python
import rospy
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist

class SimpleObstacleAvoidance:
    def __init__(self):
        rospy.init_node('obstacle_avoidance_node', anonymous=True)
        # 订阅激光雷达话题
        self.laser_sub = rospy.Subscriber('/scan', LaserScan, self.laser_callback)
        # 发布速度控制指令
        self.cmd_pub = rospy.Publisher('/cmd_vel', Twist, queue_size=1)
        self.safe_distance = 0.8  # 设定安全距离阈值（米）[reference:9]

    def laser_callback(self, data):
        # 获取前方一定角度内的最小距离
        front_distances = data.ranges[0:30] + data.ranges[-30:]  # 前方约60度范围
        min_distance = min(front_distances)
        
        move_cmd = Twist()
        if min_distance < self.safe_distance:
            # 发现障碍物：原地旋转避障
            move_cmd.linear.x = 0.0
            move_cmd.angular.z = 0.5  # 旋转角速度[reference:10]
            rospy.loginfo("障碍物过近！距离：%.2f，开始旋转", min_distance)
        else:
            # 无障碍物：直行
            move_cmd.linear.x = 0.3
            move_cmd.angular.z = 0.0
            # rospy.loginfo("前方安全，继续前进")

        self.cmd_pub.publish(move_cmd)

if __name__ == '__main__':
    try:
        SimpleObstacleAvoidance()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass