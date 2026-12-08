#!/usr/bin/env python
import rospy
import actionlib
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from geometry_msgs.msg import Quaternion
import tf.transformations as tf

def send_goal(x, y, yaw):
    # 1. 初始化ROS节点
    rospy.init_node('move_base_client_node')
    
    # 2. 创建Action客户端，连接到名为"move_base"的服务器[reference:14]
    client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
    rospy.loginfo("等待move_base动作服务器启动...")
    client.wait_for_server()
    rospy.loginfo("连接成功！")
    
    # 3. 创建导航目标点
    goal = MoveBaseGoal()
    goal.target_pose.header.frame_id = "map" # 目标点所在的坐标系
    goal.target_pose.header.stamp = rospy.Time.now()
    
    # 设置目标点的位置 (x, y)
    goal.target_pose.pose.position.x = x
    goal.target_pose.pose.position.y = y
    goal.target_pose.pose.position.z = 0.0
    
    # 设置目标点的姿态 (朝向, 用四元数表示)
    quat = tf.quaternion_from_euler(0, 0, yaw) # yaw 是偏航角(弧度)
    goal.target_pose.pose.orientation = Quaternion(*quat)
    
    # 4. 发送目标点并等待结果[reference:15]
    rospy.loginfo("正在向目标点 (%.2f, %.2f) 导航...", x, y)
    client.send_goal(goal)
    client.wait_for_result()
    
    # 5. 检查导航结果
    if client.get_state() == actionlib.GoalStatus.SUCCEEDED:
        rospy.loginfo("导航成功，已到达目标点！")
    else:
        rospy.loginfo("导航失败，未能到达目标点。")

if __name__ == '__main__':
    try:
        # 示例：导航到 (3.0, 2.0)，到达后朝向0度方向[reference:16]
        send_goal(3.0, 2.0, 0.0)
    except rospy.ROSInterruptException:
        pass