# smart_car_sim — 智能汽车竞赛仿真 (ROS1 Noetic + Gazebo)

一个可直接克隆到 Linux 虚拟机运行的 **ROS1 Noetic + Gazebo** 仿真工程，复刻视频中的
蓝色地垫竞赛场地，并实现四大功能：

| 功能 | 说明 | 关键话题 / 节点 |
|------|------|------|
| 雷达自动导航 | 360° LiDAR + AMCL 定位 + move_base 全局/局部代价地图 + 自主巡航 | `/scan` `move_base` `lidar_navigator.py` |
| 视觉 YOLO 识别 | 摄像头 YOLOv8 识别水果目标(苹果/香蕉/西兰花…)，无依赖时彩色回退 | `/camera/image_raw` `yolo_detector.py` |
| 二维码识别 | OpenCV `QRCodeDetector` 识别场地二维码 | `/qr/decoded` `qr_detector.py` |
| 视觉巡线 | 摄像头识别白色赛道线并跟随 | `/cmd_vel` `line_follower.py` |

小车自带 **360° 雷达** 与 **前视摄像头**，差速驱动，模型对应视频里的黑色四轮小车。

![simulation preview](docs/simulation_preview.png)

> 上图：仿真场地的俯视示意图（含雷达扫描圈 / 相机视场 / 白色赛道 / 水果牌 / 二维码 / 红球 / 起步区）。
> Gazebo 中的 3D 画面需在虚拟机里运行后查看。

---

## ⚠️ 关于系统版本（请先读）

你提到 **Ubuntu 18.04 + ROS1 Noetic**。事实是：

- **ROS1 Noetic 官方只支持 Ubuntu 20.04（Python 3）**。
- **Ubuntu 18.04 对应的是 ROS1 Melodic（Python 2.7）**。

两者不能“官方”直接搭配。三种可行方案（任选其一）：

1. **推荐**：用 **Ubuntu 20.04 + Noetic** 虚拟机（本工程按 Noetic 编写，开箱即用）。
2. 必须留在 18.04：装 **ROS Melodic**，本工程代码基本兼容，但需：
   - 把 `#!/usr/bin/env python3` 改为 `python`（Melodic 用 Python2），或在本工程里改用 `python3` 运行节点；
   - `cv_bridge`、`catkin` 等依赖用 Melodic 版本；
   - `xacro --inorder` 在 Melodic 无需该参数（本工程已兼容）。
3. 在 18.04 上用 **Docker 跑 Noetic 镜像**（`osrf/ros:noetic-desktop-full`），可保持 Python3。

本文档其余命令按 **Noetic / Ubuntu 20.04** 书写。

---

## 1. 依赖安装

```bash
# ROS1 Noetic 已按官方教程安装好 (ros-noetic-desktop-full)

sudo apt update
sudo apt install -y \
  ros-noetic-gazebo-ros ros-noetic-gazebo-plugins \
  ros-noetic-navigation ros-noetic-amcl ros-noetic-map-server \
  ros-noetic-move-base ros-noetic-base-local-planner \
  ros-noetic-cv-bridge ros-noetic-image-transport \
  ros-noetic-joint-state-publisher ros-noetic-robot-state-publisher \
  ros-noetic-xacro ros-noetic-rviz \
  python3-opencv python3-numpy
```

可选（启用真正的 YOLOv8，否则自动用内置彩色回退检测器）：

```bash
pip3 install ultralytics
# 首次运行会联网下载 yolov8n.pt (约 6MB)
```

---

## 2. 编译

本仓库**本身就是一个 ROS 功能包**（`package.xml` 在仓库根）。把它放进任意 catkin 工作空间的 `src/` 下编译即可：

```bash
mkdir -p ~/catkin_ws/src
cd ~/catkin_ws/src
git clone <你的仓库地址> smart_car_sim      # 克隆后即 ~/catkin_ws/src/smart_car_sim 就是功能包本身
cd ~/catkin_ws
catkin_make
source devel/setup.bash
```

> 目录就是 `工作空间/src/smart_car_sim/{package.xml, launch, urdf ...}`，**没有多余的 src 嵌套层**。

给脚本加可执行权限（克隆后若权限丢失）：

```bash
chmod +x ~/catkin_ws/src/smart_car_sim/scripts/*.py
```

---

## 3. 运行

### 3.1 启动仿真世界 + 小车

```bash
roslaunch smart_car_sim sim.launch            # 只看世界和小车
roslaunch smart_car_sim sim.launch rviz:=true # 同时打开 RViz
```

Gazebo 里应能看到：蓝色地垫 + 白色赛道 + 黑色迷宫墙 + 水果牌 / 二维码 / 红球，
以及一辆带雷达和摄像头的小车。

### 3.2 雷达自动导航（含自主巡航）

```bash
roslaunch smart_car_sim patrol.launch
```

- 启动：Gazebo + 小车 + `map_server` + `amcl` + `move_base` + 自动巡航节点。
- 小车会按 `patrol.launch` 里的 `waypoints` 顺时针巡航，并绕开墙壁。
- 也可只用 `navigation.launch`，在 RViz 里用 **2D Nav Goal** 手动点目标点：

```bash
roslaunch smart_car_sim navigation.launch
```

观察：RViz 中 `/scan` 激光点、`/map` 栅格、`/move_base/.../costmap` 代价地图、红色全局路径。

### 3.3 视觉 YOLO + 二维码识别

```bash
roslaunch smart_car_sim perception.launch
# 单独开一个终端看图像：
rqt_image_view            # 选择 /yolo/detections_image 和 /qr/detections_image
```

- `/yolo/detections_image`：水果/红球检测框 + 类别 + 置信度。
  - 装了 `ultralytics` → 真 YOLOv8；没装 → 彩色回退检测器（也能出框）。
- `/qr/detections_image`：二维码框 + 解码内容；解码结果发布到 `/qr/decoded`。

### 3.4 视觉巡线

```bash
roslaunch smart_car_sim line_follow.launch
rqt_image_view            # 选择 /line/debug_image 查看线的检测
```

> 巡线模式和导航模式 **不要同时开**（都发布 `/cmd_vel`，会互相打架）。

### 3.5 一键全套

```bash
roslaunch smart_car_sim full_demo.launch
# 导航 + 自主巡航 + YOLO + 二维码 同时运行
```

---

## 4. 话题一览

| 话题 | 类型 | 说明 |
|------|------|------|
| `/scan` | sensor_msgs/LaserScan | 雷达 |
| `/camera/image_raw` | sensor_msgs/Image | 相机原图 |
| `/camera/camera_info` | sensor_msgs/CameraInfo | 相机内参 |
| `/odom` | nav_msgs/Odometry | 里程计 |
| `/cmd_vel` | geometry_msgs/Twist | 速度指令 |
| `/map` | nav_msgs/OccupancyGrid | 静态地图 |
| `/move_base/...` | — | 导航代价地图/路径 |
| `/yolo/detections_image` | sensor_msgs/Image | YOLO 可视化 |
| `/yolo/labels` | std_msgs/String | 检测标签 `cls:conf;...` |
| `/qr/detections_image` | sensor_msgs/Image | 二维码可视化 |
| `/qr/decoded` | std_msgs/String | 二维码解码内容 |
| `/line/debug_image` | sensor_msgs/Image | 巡线可视化 |

坐标：`map → odom → base_link → {lidar_link, camera_link, *_wheel_link}`

---

## 5. 上传到 GitHub

在仓库根目录（含 `README.md` 的目录，即本工程最外层）：

```bash
git init
git add .
git commit -m "smart_car_sim: ROS1 Noetic Gazebo competition arena simulation"
git branch -M main

# 先在 GitHub 网页端 New repository 建一个空仓库，然后：
git remote add origin https://github.com/<你的用户名>/smart_car_sim.git
git push -u origin main
```

> 仓库已带 `.gitattributes`（强制 LF 换行）和 `.gitignore`，避免 launch/xacro 的 CRLF 问题、过滤掉模型权重和 build 产物。

## 6. 在虚拟机从 GitHub 克隆并运行

```bash
# Ubuntu 20.04 + ROS Noetic 环境
mkdir -p ~/catkin_ws/src && cd ~/catkin_ws/src
git clone https://github.com/<你的用户名>/smart_car_sim.git
cd ~/catkin_ws
catkin_make
source devel/setup.bash
chmod +x ~/catkin_ws/src/smart_car_sim/scripts/*.py
roslaunch smart_car_sim full_demo.launch
```

---

## 7. 常见问题

- **场地是灰白色没有贴图/纹理**：Gazebo 没找到 `model://smart_car_sim/materials`。
  确认 `sim.launch` 已设置 `GAZEBO_MODEL_PATH`/`GAZEBO_RESOURCE_PATH`（默认已设），
  并确认 `model.config` 与 `materials/` 在包根目录。
- **YOLO 日志提示 colour fallback**：没装 `ultralytics`，属正常降级；`pip3 install ultralytics` 后重开即可。
- **导航不动 / TF 报错**：等 AMCL 完成初始定位（`sim` 里初始位姿已设为 `-3.4,0,0`）；确认 `map→odom` TF 存在。
- **小车原地打转或巡线抖**：调 `line_follow.launch` 里的 `kp/kd`、`linear_speed`。
- **Ubuntu 18.04**：见文首说明，用 Melodic / 20.04 / Docker 三选一。
- **模型权重**：`yolov8n.pt` 首次运行需联网下载；离线环境请预先放到工作目录。

---

## 8. 目录结构

仓库根**就是 ROS 功能包**（不再有 `src/` 嵌套层）：

```
smart_car_sim/                     # 仓库根 = ROS 功能包 (package.xml 在根)
├── package.xml  CMakeLists.txt  model.config
├── README.md  LICENSE  .gitignore  .gitattributes
├── launch/    sim · navigation · perception · line_follow · patrol · full_demo
├── urdf/      smart_car.urdf.xacro      # 小车 + 雷达 + 摄像头 + 差速驱动
├── worlds/    arena.world               # 竞赛场地
├── maps/      arena.pgm / arena.yaml    # 与场地一致的栅格地图
├── config/    costmap_* / amcl_params / base_local_planner / rviz/sim.rviz
├── materials/ scripts/arena.material  textures/*.png   # 蓝地垫赛道/水果牌/二维码
├── scripts/   yolo_detector · qr_detector · line_follower · lidar_navigator
├── tools/     gen_assets.py · gen_map.py   # 重新生成贴图/地图
└── docs/      simulation_preview.png
```

---

## 许可
MIT License，详见 `LICENSE`。
