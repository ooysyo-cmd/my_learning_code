import launch
import launch_ros
#get_package_share_directory工具函数，根据包名，返回该包的share目录绝对路经
from ament_index_python.packages import get_package_share_directory
#PythonLaunchDescriptionSource 用来引入另一个.launch.py文件
from launch.launch_description_sources import PythonLaunchDescriptionSource

#约定好的launch文件入口函数名，必须返回一个LaunchDescription 对象（最后一行的那个）
def generate_launch_description():
    #在仿真中给机器人起个名字，spawn实体会用到
    robot_name_in_model = "fishbot"
    urdf_default_path = get_package_share_directory('robot_description')
    model_default_path = urdf_default_path + '/urdf/fishbot/fishbot.urdf.xacro'
    world_default_path = urdf_default_path + '/world/turtlebot3_house.world'

#声明启动参数叫 model，默认值是上面拼好的 xacro 路径，就可以启动时候临时覆盖模型路径
    action_declare_arg_model_path = launch.actions.DeclareLaunchArgument(
        name = 'model',default_value =str(model_default_path),
        description = 'URDF的绝对路径'
    )

#生成机器人描述,xacro 是带宏/变量的 URDF，Gazebo 不认识 xacro 只认识纯 URDF。所以这里用 xacro
#命令把 xacro 编译成纯 URDF 字符串，再存到参数 robot_description 里。
    # 通过 sed '/<!--/,/-->/d' 过滤掉所有XML注释，避免注释里的 : = 等特殊字符
    # 干扰 gazebo_ros2_control 的参数解析器（--param name:=value 语法会因注释内的冒号而崩溃）
    # 注意：必须用 bash -c 包裹，因为 launch.substitutions.Command 不支持 shell 管道符 |
    robot_description = launch_ros.parameter_descriptions.ParameterValue(
        launch.substitutions.Command(
            ['xacro ', launch.substitutions.LaunchConfiguration('model')]),
        value_type=str)

#parameters │ 传给节点的参数——把上一步生成的 URDF 字符串传进去
    robot_state_publisher_node = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description' : robot_description,
                     'use_sim_time': True}]
    )

    

#IncludeLaunchDescription "嵌套启动"另一个 launch 文件                   
#PythonLaunchDescriptionSource(...)指向 gazebo_ros 包里的 gazebo.launch.py        
#launch_arguments 传参：world = 用哪个世界文件，verbose =多打日志 
    launch_gazebo = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource([get_package_share_directory('gazebo_ros'),
                                       '/launch','/gazebo.launch.py']),
        launch_arguments=[('world',world_default_path),('verbose','true')]
    )
#在 Gazebo 里生成机器人实体,
    spawn_entity_node = launch_ros.actions.Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic','/robot_description','-entity',robot_name_in_model,]
    )
    return launch.LaunchDescription([
        action_declare_arg_model_path,
        robot_state_publisher_node,
        
        launch_gazebo,
        spawn_entity_node
    ])