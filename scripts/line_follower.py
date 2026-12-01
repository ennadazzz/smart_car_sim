#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
line_follower.py  --  visual line following (视觉巡线)

Follows the white line drawn on the blue competition mat using the front
camera.  Thresholds white pixels in the lower part of the image, computes the
horizontal offset of the line centroid and publishes /cmd_vel accordingly.

Publishes:
  /cmd_vel                (geometry_msgs/Twist)
  /line/debug_image       (sensor_msgs/Image)  -- debug overlay

NOTE: do not run move_base at the same time (both publish /cmd_vel).
"""
import rospy
import cv2
import numpy as np
from sensor_msgs.msg import Image
from geometry_msgs.msg import Twist
from cv_bridge import CvBridge

try:
    from cv_bridge import CvBridgeError
except Exception:  # pragma: no cover
    CvBridgeError = Exception


class LineFollower(object):
    def __init__(self):
        rospy.init_node("line_follower", anonymous=False)
        self.image_topic = rospy.get_param("~image_topic", "/camera/image_raw")
        self.linear_speed = float(rospy.get_param("~linear_speed", 0.22))
        self.kp = float(rospy.get_param("~kp", 1.2))
        self.kd = float(rospy.get_param("~kd", 0.3))
        self.max_ang = float(rospy.get_param("~max_angular", 1.0))
        self.roi_top = float(rospy.get_param("~roi_top", 0.55))   # fraction of height

        self.bridge = CvBridge()
        self.last_err = 0.0
        self.cmd_pub = rospy.Publisher("/cmd_vel", Twist, queue_size=1)
        self.dbg_pub = rospy.Publisher("/line/debug_image", Image, queue_size=1)
        self.sub = rospy.Subscriber(self.image_topic, Image, self.on_image, queue_size=1)
        rospy.loginfo("line_follower ready on %s", self.image_topic)

    def on_image(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except CvBridgeError as e:
            rospy.logwarn_throttle(5.0, "cv_bridge error: %s", e)
            return

        h, w = frame.shape[:2]
        y0 = int(h * self.roi_top)
        roi = frame[y0:h, :]

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        # white line: low saturation, high value
        mask = cv2.inRange(hsv, (0, 0, 170), (180, 60, 255))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))

        err_norm = None
        cx = None
        m = cv2.moments(mask, binaryImage=True)
        if m["m00"] > 200:  # enough white pixels -> line found
            cx = int(m["m10"] / m["m00"])
            cy = int(m["m01"] / m["m00"])
            err_norm = (cx - w / 2.0) / (w / 2.0)
            cv2.circle(roi, (cx, cy), 8, (0, 0, 255), -1)
            cv2.line(roi, (w // 2, 0), (w // 2, roi.shape[0]), (255, 0, 0), 1)

        twist = Twist()
        if err_norm is not None:
            d_err = err_norm - self.last_err
            ang = -(self.kp * err_norm + self.kd * d_err)
            ang = max(-self.max_ang, min(self.max_ang, ang))
            twist.linear.x = self.linear_speed * (1.0 - 0.5 * abs(err_norm))
            twist.angular.z = ang
            self.last_err = err_norm
        else:
            # lost the line -> stop forward, rotate slowly to search
            twist.linear.x = 0.0
            twist.angular.z = 0.0
            rospy.logwarn_throttle(3.0, "line not found")

        self.cmd_pub.publish(twist)

        # debug overlay
        cv2.putText(roi, "err=%.2f" % (err_norm if err_norm is not None else 0.0),
                    (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        try:
            self.dbg_pub.publish(self.bridge.cv2_to_imgmsg(roi, encoding="bgr8"))
        except CvBridgeError:
            pass


if __name__ == "__main__":
    try:
        LineFollower()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
