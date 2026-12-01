#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
yolo_detector.py  --  YOLO object recognition (视觉 YOLO 识别)

Runs a real YOLO model (Ultralytics YOLOv8) on the camera stream when the
`ultralytics` package is installed.  If it is not available (or the model
cannot be loaded) it falls back to a dependency-free colour/shape detector so
the demo still produces detection boxes on the fruit boards and red ball.

Install the real detector with:
    pip3 install ultralytics
    # first run downloads yolov8n.pt automatically (needs internet once)

Publishes:
  /yolo/detections_image   (sensor_msgs/Image)   boxes + labels overlay
  /yolo/labels             (std_msgs/String)     "cls:conf; cls:conf; ..."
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

# COCO classes we care about in this competition (subset of the 80)
FRUIT_COLORS = {
    "apple": (0, 0, 255), "banana": (0, 215, 255), "broccoli": (60, 170, 60),
    "orange": (0, 140, 255), "tomato": (0, 0, 230),
}


class YoloDetector(object):
    def __init__(self):
        rospy.init_node("yolo_detector", anonymous=False)
        self.image_topic = rospy.get_param("~image_topic", "/camera/image_raw")
        self.model_path = rospy.get_param("~model", "yolov8n.pt")
        self.use_yolo = bool(rospy.get_param("~use_yolo", True))
        self.conf = float(rospy.get_param("~conf", 0.30))

        self.bridge = CvBridge()
        self.pub_img = rospy.Publisher("/yolo/detections_image", Image, queue_size=1)
        self.pub_lbl = rospy.Publisher("/yolo/labels", String, queue_size=1)

        self.model = None
        if self.use_yolo:
            self.model = self._try_load_yolo()
        if self.model is None:
            rospy.logwarn("YOLO model unavailable -> using colour fallback detector. "
                          "Install with: pip3 install ultralytics")

        self.sub = rospy.Subscriber(self.image_topic, Image, self.on_image, queue_size=1)
        rospy.loginfo("yolo_detector ready on %s (mode=%s)",
                      self.image_topic, "YOLO" if self.model else "colour-fallback")

    def _try_load_yolo(self):
        try:
            from ultralytics import YOLO
        except Exception as e:
            rospy.logwarn("ultralytics import failed: %s", e)
            return None
        try:
            m = YOLO(self.model_path)
            # warm-up so the first frame is not slow
            m.predict(np.zeros((320, 320, 3), dtype=np.uint8), verbose=False)
            rospy.loginfo("loaded YOLO model: %s", self.model_path)
            return m
        except Exception as e:
            rospy.logwarn("YOLO model load failed: %s", e)
            return None

    # ------------------------------------------------------------------
    def on_image(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except CvBridgeError as e:
            rospy.logwarn_throttle(5.0, "cv_bridge error: %s", e)
            return

        labels = []
        if self.model is not None:
            frame, labels = self._run_yolo(frame)
        else:
            frame, labels = self._run_colour(frame)

        if labels:
            rospy.loginfo_throttle(1.0, "detections: " + ", ".join(labels))
        try:
            self.pub_img.publish(self.bridge.cv2_to_imgmsg(frame, encoding="bgr8"))
        except CvBridgeError:
            pass
        self.pub_lbl.publish(String(data=";".join(labels)))

    def _run_yolo(self, frame):
        labels = []
        results = self.model.predict(frame, conf=self.conf, verbose=False)
        for r in results:
            names = r.names
            for box in r.boxes:
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                cls_id = int(box.cls[0].item())
                score = float(box.conf[0].item())
                name = names.get(cls_id, str(cls_id))
                color = FRUIT_COLORS.get(name, (60, 220, 60))
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, "%s %.2f" % (name, score), (x1, max(15, y1 - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                labels.append("%s:%.2f" % (name, score))
        return frame, labels

    def _run_colour(self, frame):
        """Dependency-free fallback: label coloured targets (fruits + red ball)."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        ranges = {
            "apple": [((0, 120, 70), (10, 255, 255)), ((170, 120, 70), (180, 255, 255))],
            "banana": [((20, 120, 120), (35, 255, 255))],
            "broccoli": [((40, 80, 60), (85, 255, 255))],
        }
        labels = []
        for name, rlist in ranges.items():
            mask = None
            for lo, hi in rlist:
                m = cv2.inRange(hsv, np.array(lo), np.array(hi))
                mask = m if mask is None else cv2.bitwise_or(mask, m)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in cnts:
                area = cv2.contourArea(c)
                if area < 700:
                    continue
                x, y, w, h = cv2.boundingRect(c)
                color = FRUIT_COLORS.get(name, (60, 220, 60))
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, "%s ~0.50" % name, (x, max(15, y - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                labels.append("%s:0.50" % name)
        return frame, labels


if __name__ == "__main__":
    try:
        YoloDetector()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
