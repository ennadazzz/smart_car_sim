#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qr_detector.py  --  QR code recognition (二维码识别)

Detects and decodes QR codes in the camera stream with OpenCV's built-in
QRCodeDetector (no extra dependencies).  Publishes the decoded text and a
debug image with the QR outline and payload drawn.

Publishes:
  /qr/decoded             (std_msgs/String)     latest decoded payload
  /qr/detections_image    (sensor_msgs/Image)   debug overlay
"""
import rospy
import cv2
import numpy as np
from std_msgs.msg import String
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

try:
    from cv_bridge import CvBridgeError
except Exception:  # pragma: no cover
    CvBridgeError = Exception


class QRDetector(object):
    def __init__(self):
        rospy.init_node("qr_detector", anonymous=False)
        self.image_topic = rospy.get_param("~image_topic", "/camera/image_raw")
        self.bridge = CvBridge()
        self.det = cv2.QRCodeDetector()
        self.pub_text = rospy.Publisher("/qr/decoded", String, queue_size=1, latch=True)
        self.pub_img = rospy.Publisher("/qr/detections_image", Image, queue_size=1)
        self.last_data = None
        self.sub = rospy.Subscriber(self.image_topic, Image, self.on_image, queue_size=1)
        rospy.loginfo("qr_detector ready on %s", self.image_topic)

    def on_image(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except CvBridgeError as e:
            rospy.logwarn_throttle(5.0, "cv_bridge error: %s", e)
            return

        try:
            data, pts, _ = self.det.detectAndDecode(frame)
        except cv2.error:
            data, pts = "", None

        if pts is not None and data:
            pts = pts.astype(int).reshape(-1, 2)
            cv2.polylines(frame, [pts], True, (0, 255, 0), 3)
            x, y = pts[0]
            cv2.putText(frame, "QR: %s" % data, (x, max(20, y - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            if data != self.last_data:
                self.last_data = data
                rospy.loginfo("QR decoded: %s", data)
                self.pub_text.publish(String(data=data))
        elif pts is not None:
            pts = pts.astype(int).reshape(-1, 2)
            cv2.polylines(frame, [pts], True, (0, 200, 255), 2)

        try:
            self.pub_img.publish(self.bridge.cv2_to_imgmsg(frame, encoding="bgr8"))
        except CvBridgeError:
            pass


if __name__ == "__main__":
    try:
        QRDetector()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
