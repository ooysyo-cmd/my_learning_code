# Fishbot ROS2 项目回顾

## 一、仿真环境

| 做了什么 | 关键点 |
|---|---|
| 配通 turtlebot3_world | 先 source turtlebot3_ws，再 source fishbot_ws |
| launch 文件改用 turtlebot3_world.world | `gazebo_sim.launch.py` 第14行 |

### 启动命令

```bash
source /home/ysy/turtlebot3_ws/install/setup.bash
source /home/ysy/My_bot_learning/base_fishbot_ws/install/setup.bash
ros2 launch robot_description gazebo_sim.launch.py
```

## 二、Nav2 导航

| 文件 | 作用 |
|---|---|
| `config/nav2_params.yaml` | 复制的官方参数，加了中文注释 |
| `launch/nav_gazebo.launch.py` | 调用官方 `bringup_launch.py`，传地图+参数+Rviz |

### 修复的错误

- AMCL `robot_model_type`：`"differential"` → `"nav2_amcl::DifferentialMotionModel"`
- BT `plugin_lib_names`：删掉不存在的 `drive_on_heading` 和 `assisted_teleop`

### 导航架构速记

```
Rviz 点目标 → BT Navigator(行为树) → Planner(Navfn) → Controller(DWB) → VelocitySmoother → /cmd_vel
                                                     ↑                    ↑
                                              GlobalCostmap          LocalCostmap
                                              (整张地图)             (3m×3m窗口)
```

## 三、Cartographer SLAM

| 文件 | 来源 | 改动 |
|---|---|---|
| `config/backpack_2d.lua` | 官方复制 | `tracking_frame`→`base_footprint`，`use_odometry`→`true`，`num_laser_scans`→1，`num_subdivisions_per_laser_scan`→1 |
| `launch/backpack_2d.launch.py` | 官方复制 | 删掉自带 robot_state_publisher，配置目录指向 robot_description，雷达 remap `scan→/scan` |

### 修复的问题

- 地图闪烁 → Rviz Map Topic 用 `Transient Local`
- TF 树断裂 → `provide_odom_frame = true`
- 雷达警告 → `num_subdivisions_per_laser_scan = 1`

### 启动命令

```bash
# 终端1：仿真 + 小车
ros2 launch robot_description gazebo_sim.launch.py

# 终端2：Cartographer SLAM（两个 launch 文件都能用）
ros2 launch robot_description backpack_2d.launch.py   # 官方适配版
ros2 launch robot_description cartographer.launch.py  # 自己写的
```

### cartographer_ros 源码 bug 修复

你克隆的 `src/cartographer_ros` 有 gflags 重复定义 bug：`offline_node.cpp`（在共享库里）和 `node_main.cpp` 的 5 个 flag 冲突：
`collect_metrics`、`configuration_directory`、`load_state_filename`、`load_frozen_state`、`save_state_filename`

修改 `src/cartographer_ros/cartographer_ros/src/node_main.cpp`：这 5 个 flag 从 `DEFINE_*` 改成 `DECLARE_*`（只声明不定义，定义由共享库提供）。

### 丢定位 (map→odom TF 消失)

改 `config/backpack_2d.lua`：
- `num_accumulated_range_data`：10 → **15**（更多帧一起匹配）
- 新增 `use_online_correlative_scan_matching = true`（实时相关匹配）

操作上：慢走慢转，避免猛打方向。

## 四、待处理

Cartographer Rviz 里的 **Map → Topic → Value** 需要手动填 `/map`

## 五、TF 树

```
map → odom → base_footprint → base_link → radar_link/camera_link/imu_link/wheels
 ↑       ↑          ↑
Cartographer  diff_drive  URDF固定关节
```

## 六、多设备隔离

```bash
export ROS_DOMAIN_ID=42   # 0-101，默认值是0

```
同 ID 的节点才能互通。建议写入 `~/.bashrc`。

## 七、路径规划算法

### 全局规划器（走哪条路）

#### Dijkstra（势场法）
起点出发，像水波一样向四周扩散，找到最短路径。

- 特点：保证最短路径，但探索了所有方向（慢）
- 每个格子都有代价值，障碍物=无穷大

#### A*（A-Star，启发式搜索）
Dijkstra + 启发函数 `h(n)`（到目标的估算距离），朝目标方向优先探索。

- 特点：Dijkstra 的加速版，保证最短路径（满足可纳性时）
- Nav2 默认：`NavfnPlanner(use_astar=true)`

```
Dijkstra 扩散:              A* 扩散:
· · · · · · ·              · · · · · · ·
· S → → → → G              · S → → → G ·
· · · · · · ·              · · · ██ · · ·
· · ██ · · ·               · · · ██ · · ·
```

#### Theta*（角度优化 A*）
A* 的路径是 45° 折线，Theta* 允许任意角度，路径更短更平滑。

- Nav2 插件：`SmacPlanner(Hybrid-A*)`

```
A* 路径:     Theta* 路径:
┌─┐             ╱
│ └─┐         ╱
│   └──G     S───────G
S
```

#### RRT / RRT*（快速随机树）
不是搜格子，而是随机撒点连成树。

- RRT：快速但不保证最优
- RRT*：边搜边优化，渐进最优
- 适合：高维空间（机械臂）、非完整约束（车）

#### PRM（概率路线图）
先在地图上撒随机点连成路网，之后每次规划只需查图。

- 预处理（慢）+ 查询（快）
- 适合：同一张地图反复规划
- Nav2：`SmacPlanner(2D)`

#### Nav2 内置全局规划器速查

| 规划器 | 算法 | 特点 |
|--------|------|------|
| NavfnPlanner | Dijkstra / A* | 基础、可靠、默认 |
| SmacPlanner-2D | A* + 非全向代价 | 支持任意形状 footprint |
| SmacPlanner-Hybrid | Hybrid-A* | 支持速度/转向约束 |
| ThetaStarPlanner | Theta* | 路径更短更平滑 |

---

### 局部控制器（怎么走）

#### Pure Pursuit（纯追踪）
在路径前方画个圆，追着圆和路径的交点走。简单，但弯道会切角。

#### DWB（动态窗口法）
生成一堆候选轨迹 → 打分 → 最优者执行。Nav2 默认控制器。

```
候选轨迹:
  →→→→→  (8.2)
   ↘↘↘   (5.1)
    →→→  (9.5) ← 选中，发 /cmd_vel
     →→→ (7.8)

7个 critics: PathDist(32) GoalDist(24) PathAlign(32) GoalAlign(24)
             RotateToGoal(32) BaseObstacle(0.02) Oscillation
```

#### MPC（模型预测控制）
DWB 的升级版，不只一步贪心，而是预测未来 N 步。适合高速、精确跟踪。

- Nav2 插件：`MPPIController`

#### Regulated Pure Pursuit（受控纯追踪）
Pure Pursuit + 速度自适应（离目标近减速、弯道急减速、离路径远降速）。

- Nav2 默认备选控制器

#### Nav2 内置控制器速查

| 控制器 | 算法 | 避障 | 特点 |
|--------|------|:--:|------|
| DWB | 动态窗口 | ✅ | 功能最全，默认 |
| RPP | 纯追踪+限速 | ❌ | 简单可靠 |
| MPPI | 模型预测控制 | ✅ | 高性能 |
| TEB | 时间弹性带 | ✅ | 非完整约束优化 |

### 选型建议

| 场景 | 推荐组合 |
|------|---------|
| 室内小车 (2D LiDAR) | NavfnPlanner + DWB |
| 高速差速车 | SmacPlanner + MPPI |
| 阿克曼（汽车） | Smac-Hybrid + TEB |
| 教学/理解原理 | 自己写 CustomPlanner + CustomController |

### 性能参数字典

生成到 `config/nav2_params2.yaml`：

```yaml
planner_server:
  planner_plugins: ["GridBased"]
  GridBased:
    plugin: "nav2_navfn_planner/NavfnPlanner"
    tolerance: 0.5        # 目标点容差(米)，越小越精确但可能规划失败
    use_astar: false      # false=Dijkstra(慢但最优), true=A*(快)
    allow_unknown: true   # 是否允许穿过未知区域

controller_server:
  min_x_velocity_threshold: 0.001   # 低于此速度视为"停了"
  controller_frequency: 20.0        # 控制频率(Hz)，越高越平滑但吃CPU
  controller_plugins: ["FollowPath"]
  FollowPath:
    plugin: "dwb_core::DWBLocalPlanner"
    min_vel_x: 0.0          # 最小线速度(m/s)
    max_vel_x: 0.26         # 最大线速度(m/s)
    max_vel_theta: 1.0      # 最大角速度(rad/s)
    acc_lim_x: 2.5          # 线加速度限制
    acc_lim_theta: 3.2      # 角加速度限制
    vx_samples: 20          # 线速度采样数(候选轨迹数=vx*vy*vtheta)
    vtheta_samples: 20      # 角速度采样数
    sim_time: 1.7           # 前向仿真时间(秒)，越长轨迹越长

local_costmap:
  local_costmap:
    width: 3                # 局部代价地图尺寸(米)
    height: 3
    resolution: 0.05        # 栅格分辨率(米/格)

global_costmap:
  global_costmap:
    robot_radius: 0.12      # 机器人半径(膨胀用)
    resolution: 0.05
```

### 自定义插件开发要点

- Planner：继承 `nav2_core::GlobalPlanner`，实现 `createPlan(start, goal)` → 返回 Path
- Controller：继承 `nav2_core::Controller`，实现 `computeVelocityCommands()` → 返回 cmd_vel
- 三文件配套：`.hpp` + `.cpp`（含 `PLUGINLIB_EXPORT_CLASS`）+ `.xml`
- `package.xml` 必须导出：`<nav2_core plugin="${prefix}/xxx_plugin.xml" />`
- `nav2_params.yaml` 注册：`plugin: "包名/类名"`（和 `.xml` 的 `class name` 一致）

### 本次对话的核心问题与知识点

#### 问题清单

| 问题 | 根因 |
|------|------|
| `ModuleNotFoundError: robot_application.init_robot_pose` | `.py` 文件放在包目录外，`find_packages()` 扫不到 |
| `rosdil_default_generators` 找不到 | `rosidl` 拼成了 `rosdil`（少了 i），CMakeLists + package.xml 共4处 |
| TF extrapolation into the past | `rclpy.time.Time(seconds=0)` 不等于"最新"，应改用 `Time()` |
| `map` frame does not exist | 单跑 `get_robot_pose` 没启动 Nav2，`map` 帧需要 AMCL 发布 |
| `SpeechText` vs `SpeachText` | .srv 文件名、CMakeLists、Python import 三处命名不一致 |
| `glob['...']` TypeError | 方括号是取值，`glob.glob()` 才是函数调用 |
| `MotionController` is not a member | 基类是 `MotionControl`，多写了 `ler`（3个文件都要改） |
| `autopartol` vs `autopatrol` | 包名改了但 `setup.cfg`、`resource/` 没同步，共5处需一致 |
| `libexec` 目录不存在 | `setup.cfg` 的 `script_dir` 还指向旧包名 |
| `getFeedback()` → None | action 反馈异步，第一次可能没收到，需判空 |
| YAML 解析失败 | 根键 `patrol_node:` 不能有缩进，列表要用 `[a,b,c]` 单行 |
| `espeakng` not found | `pip install espeakng`（不是 espeaking） |
| `test_plugin.cpp` 不存在 | CMakeLists 注册了但没创建文件 |

#### 关键知识点

1. **ROS2 Python 包结构**：`package.xml`、`setup.py`、`setup.cfg`、`resource/` 四处包名必须一致；`.py` 必须在包目录下
2. **TF 查询**：`rclpy.time.Time()` 空构造 = 最新；先 `can_transform` 再 `lookup_transform`
3. **自定义接口(.srv)**：文件名 = CMakeLists 引用名 = Python import 类名；拼写是 `rosidl`（不是 `rosdil`）
4. **YAML 格式**：`node_name:` 顶格 → `ros__parameters:` 缩进2格 → 参数缩进4格
5. **编译习惯**：`--packages-select` 只编当前包；改名/删包后清理 `build/` 和 `install/`

