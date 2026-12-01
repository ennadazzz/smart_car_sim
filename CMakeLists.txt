cmake_minimum_required(VERSION 3.0.2)
project(smart_car_sim)

find_package(catkin REQUIRED)

catkin_package()

########## install ##########
install(DIRECTORY launch urdf worlds config maps materials
        DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION})

install(FILES model.config
        DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION})

install(PROGRAMS
        scripts/line_follower.py
        scripts/yolo_detector.py
        scripts/qr_detector.py
        scripts/lidar_navigator.py
        DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION})
