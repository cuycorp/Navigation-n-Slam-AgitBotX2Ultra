# X2: builds the 14 AgiBot interface definitions in interface/ (see README.md).
# Simpler than AgiBot's own CMakeLists: no prebuilt aarch64 fallback, only builtin_interfaces as dependency.
cmake_minimum_required(VERSION 3.8)
project(aimdk_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(builtin_interfaces REQUIRED)

# Every .msg and .srv under interface/, with AgiBot's folder layout kept so `diff -r` against the SDK works.
file(GLOB_RECURSE INTERFACE_FILES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR}
  "${CMAKE_CURRENT_SOURCE_DIR}/interface/*.msg"
  "${CMAKE_CURRENT_SOURCE_DIR}/interface/*.srv")

rosidl_generate_interfaces(${PROJECT_NAME}
  ${INTERFACE_FILES}
  DEPENDENCIES builtin_interfaces)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
