#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lidar_navigator.py  --  LiDAR autonomous navigation (雷达自动导航)

Drives the car autonomously through a list of waypoints using move_base
(AMCL localization + global/local costmaps + LiDAR obstacle layer).
This is the "autonomous navigation" demo; the actual planning/avoidance is
done by move_base, this node just feeds goals and sequences them.

Run under navigation.launch / patrol.launch (move_base must be up).
Params:
  ~waypoints : list of [x, y] in the map frame
  ~loop      : bool, repeat forever (default true)
"""
import math
import rospy
import actionlib
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal


def yaw_to_quat(yaw):
    return (0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0))


class LidarNavigator(object):
    def __init__(self):
        rospy.init_node("lidar_navigator", anonymous=False)
        wps = rospy.get_param("~waypoints", [[-4.5, 0.0], [0.0, -3.0], [4.0, 0.0]])
        self.waypoints = [(float(p[0]), float(p[1])) for p in wps]
        self.loop = bool(rospy.get_param("~loop", True))
        self.goal_timeout = float(rospy.get_param("~goal_timeout", 0.0))  # 0 = wait forever

        self.client = actionlib.SimpleActionClient("move_base", MoveBaseAction)
        rospy.loginfo("waiting for move_base action server ...")
        self.client.wait_for_server()
        rospy.loginfo("move_base connected. %d waypoints loaded.", len(self.waypoints))

    def make_goal(self, x, y, yaw):
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = "map"
        goal.target_pose.header.stamp = rospy.Time.now()
        goal.target_pose.pose.position.x = x
        goal.target_pose.pose.position.y = y
        q = yaw_to_quat(yaw)
        goal.target_pose.pose.orientation.x = q[0]
        goal.target_pose.pose.orientation.y = q[1]
        goal.target_pose.pose.orientation.z = q[2]
        goal.target_pose.pose.orientation.w = q[3]
        return goal

    def run(self):
        rospy.sleep(2.0)  # let AMCL settle
        n = len(self.waypoints)
        rounds = 0
        while not rospy.is_shutdown():
            for i, (x, y) in enumerate(self.waypoints):
                if rospy.is_shutdown():
                    return
                # face the next waypoint
                nx, ny = self.waypoints[(i + 1) % n]
                yaw = math.atan2(ny - y, nx - x)
                goal = self.make_goal(x, y, yaw)
                rospy.loginfo("goal %d/%d -> (%.2f, %.2f)", i + 1, n, x, y)
                self.client.send_goal(goal)
                if self.goal_timeout > 0:
                    finished = self.client.wait_for_result(rospy.Duration(self.goal_timeout))
                else:
                    finished = self.client.wait_for_result()
                state = self.client.get_state()
                if finished and state == 3:  # SUCCEEDED
                    rospy.loginfo("  reached.")
                else:
                    rospy.logwarn("  goal not reached (state=%s)", str(state))
            rounds += 1
            if not self.loop:
                rospy.loginfo("patrol finished after %d round(s).", rounds)
                break
            rospy.loginfo("patrol round %d complete, looping.", rounds)
        rospy.loginfo("lidar_navigator stopped.")


if __name__ == "__main__":
    try:
        LidarNavigator().run()
    except rospy.ROSInterruptException:
        pass
