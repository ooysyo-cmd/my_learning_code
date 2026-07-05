import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
def generate_launch_description():
    #get_package_share_directory找到这个包的安装目录（install下）
    urdf_default_path = get_package_share_directory('robot_description')
    model_default_path = urdf_default_path + '/urdf/first_robot.urdf'
    rviz_default_path = urdf_default_path + '/config/rviz/rviz.rviz'
    #声明mode_path这个值可以在启动时候改，换模型改参数即可;
    action_declare_arg_mode_path = launch.actions.DeclareLaunchArgument(
        name = 'model',default_value = str(model_default_path),
        description = 'URDF的绝对路径'
    )
    #launch_ros包：加上ros2专属功能;parameter_descriptions参数描述模块; ParameterValue类：把 launch 系统里的值，正确编码成 ROS2 节点能接受的参数值。
    robot_description = launch_ros.parameter_descriptions.ParameterValue(
        #substitutions类，在运行到parameters 里的 ParameterValue时，若指定了别的参数模型则启动该命令
        #Command：执行shell命令并抓取输出，Command(['cat', path])
        launch.substitutions.Command(
            #Command cat 终端里执行 cat 那个文件，拿到文件的内容（URDF 的 XML文本）
            #cat后带空格  使用xacro 直接cat改为xacro,记得启动时输出model:=
            ['xacro ', launch.substitutions.LaunchConfiguration('model')]
        ),
        #告诉参数服务器：“这个参数解析完后就是一个纯字符串，不要尝试推断或解析它的类型，
    )
    #robot_state_publisher需要urdf的文本内容而不是路径
    #robot_state_publisher接受joint_state_publisher发来的关节状态，进而更新tf
    robot_state_publisher_node = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description':robot_description}]
    )
    #只能发布/joint_states，不能控制
    joint_state_publisher_node = launch_ros.actions.Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
    )

    #launch.Action基类，launch_ros.actions.Node ros2专属：启动一个节点进程
    #同时继承 launch.Action 和 launch_ros的节点管理逻辑，所以它兼备：作为 Action 参与 launch事件循环、作为 ROS2 节点接受生命周期管理。
    rviz_node = launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d',rviz_default_path]
    )
    #arguments命令行参数，相当于在终端中执行;春字符串列表，运行时不能改
    #parameters ros2参数服务器通道，能在运行时更改
    return launch.LaunchDescription([
        action_declare_arg_mode_path,
        joint_state_publisher_node,
        robot_state_publisher_node,
        rviz_node
    ])