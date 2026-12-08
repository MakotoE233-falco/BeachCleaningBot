#!/usr/bin/env python
import rospy
from geometry_msgs.msg import Twist

def move_straight():
    # 1. 初始化ROS节点
    rospy.init_node('move_straight_node', anonymous=True)
    
    # 2. 创建一个Publisher，发布到'/cmd_vel'话题
    pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)
    
    # 3. 设置循环频率为10Hz
    rate = rospy.Rate(10) 
    
    # 4. 创建一个Twist消息并设置速度
    vel_msg = Twist()
    vel_msg.linear.x = 0.1   # 前进速度 0.1 m/s
    vel_msg.angular.z = 0    # 角速度为0，直线运动
    
    rospy.loginfo("开始直线运动，持续3秒...")
    
    # 5. 循环发布指令3秒
    start_time = rospy.Time.now().to_sec()
    while rospy.Time.now().to_sec() - start_time < 3.0:
        pub.publish(vel_msg)
        rate.sleep()
    
    # 6. 停止机器人
    vel_msg.linear.x = 0
    pub.publish(vel_msg)
    rospy.loginfo("机器人已停止。")

if __name__ == '__main__':
    try:
        move_straight()
    except rospy.ROSInterruptException:
        pass