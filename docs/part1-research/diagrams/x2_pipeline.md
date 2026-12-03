

# X2 navigation pipeline: sensors to walking commands

Stages run top to bottom (① to ⑤). Solid arrows are the runtime data flow; dotted arrows are the mapping-phase output and the backup IMU.

```mermaid
flowchart TB
    subgraph S1["① Sensors (AimDK HAL)"]
        direction LR
        LIDAR["Chest LiDAR<br/>RoboSense E1R"]
        LIMU["LiDAR built-in IMU"]
        IMU["Chest + torso IMUs"]
        ENC["Joint encoders"]
        RGBD["Head RGB-D camera"]
    end

    subgraph S2["② State estimation"]
        direction LR
        RSP["robot_state_publisher"]
        LIO["LiDAR-inertial odometry<br/>FAST-LIO2"]
    end

    subgraph S3["③ Map and localization"]
        direction LR
        MAP[("Saved map<br/>3D cloud + 2D grid")]
        LOC["Localization on saved map"]
    end

    subgraph S4["④ Nav2"]
        direction LR
        GOAL(["Goal: meeting room"])
        BT["BT navigator"]
        COST["Global + local costmaps"]
        PLAN["Planner server"]
        CTRL["Controller server"]
        SMOOTH["Velocity smoother"]
        COLL["Collision monitor"]
        FINAL["Precise final approach"]
    end

    subgraph S5["⑤ Robot"]
        direction LR
        ADAPT["Adapter<br/>cmd_vel → McLocomotionVelocity"]
        GAIT["AgiBot gait controller"]
    end

    LIDAR -- "PointCloud2, 10 Hz" --> LIO
    LIMU -- "Imu, 200 Hz" --> LIO
    IMU -. "Imu, 500 Hz (backup)" .-> LIO
    ENC -- "joint_states" --> RSP
    RSP -- "TF base → sensors" --> LIO

    LIO -. "mapping phase only" .-> MAP
    LIO -- "odom → base_link" --> LOC
    MAP -- "reference map" --> LOC
    LIDAR -- "scan matching" --> LOC

    LOC -- "map → odom" --> COST
    MAP -- "static layer" --> COST
    LIDAR -- "obstacle layer" --> COST
    RGBD -- "voxel layer" --> COST

    GOAL -- "NavigateToPose" --> BT
    BT -- "compute path" --> PLAN
    COST --> PLAN
    PLAN -- "global path" --> CTRL
    COST --> CTRL
    CTRL -- "cmd_vel" --> SMOOTH
    SMOOTH -- "smoothed cmd_vel" --> COLL
    COLL -- "safe cmd_vel" --> FINAL
    LOC -- "current pose" --> FINAL

    FINAL -- "cmd_vel" --> ADAPT
    ADAPT -- "/aima/mc/locomotion/velocity, 50 Hz" --> GAIT
```
