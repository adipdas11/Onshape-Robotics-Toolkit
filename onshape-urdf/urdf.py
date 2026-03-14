import os
import shutil
import re
from loguru import logger as LOGGER
from lxml import etree as ET
from onshape_robotics_toolkit.robot import Robot
from onshape_robotics_toolkit.utilities.helpers import setup_file_logging, setup_console_logging
from onshape_robotics_toolkit.connect import Client
from onshape_robotics_toolkit.parse import CAD
from onshape_robotics_toolkit.graph import KinematicGraph
from onshape_robotics_toolkit.formats import URDFSerializer
from onshape_robotics_toolkit.config import get_active_session, NameOverrideEntry

# Set working directory to the directory of this script
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ================= CONFIGURATION =================
name = "xarm5"
url = "https://cad.onshape.com/documents/5667463391634972f7d83f62/w/003cefe8713627672858b4d1/e/87eb487e04ba69a471c0f114"

# ROS 2 Package Name
pkg_name = f"{name}_description"
output_dir = f"output/{pkg_name}"

# Default Color (RGBA)
DEFAULT_COLOR = "0.8 0.8 0.8 1.0"
# =================================================

# Create ROS 2 Package Directory Structure
folders = [
    output_dir,
    os.path.join(output_dir, "urdf"),
    os.path.join(output_dir, "meshes"),
    os.path.join(output_dir, "launch"),
    os.path.join(output_dir, "rviz"),
    os.path.join(output_dir, "doc")
]
# Clear and set mesh directory
mesh_dir = os.path.join(output_dir, "meshes")
if os.path.exists(mesh_dir):
    shutil.rmtree(mesh_dir)

# Create main folder and subfolders
for folder in folders:
    os.makedirs(folder, exist_ok=True)

# Setup logging
setup_file_logging(os.path.join(output_dir, f"{name}.log"), level="INFO")
setup_console_logging(level="INFO")

client = Client(env="../key.env")

# Robot initialization
cad = CAD.from_url(url, client=client, max_depth=0)
graph = KinematicGraph.from_cad(cad, use_user_defined_root=True)

# Clean names
session = get_active_session()
for node in graph.nodes:
    default_name = str(node)
    new_name = re.sub(r'_\d+$', '', default_name)
    if new_name != default_name:
        session.names.parts[default_name] = NameOverrideEntry(name=new_name, original=default_name)

# Build robot
robot = Robot.from_graph(graph, client=client, name=name)

# ---------------- ROS 2 PACKAGE GENERATION ----------------

def generate_package_xml(pkg_name, path):
    content = f"""<?xml version="1.0"?>
<?xml-model href="http://download.ros.org/schema/package_format3.xsd" schematypens="http://www.w3.org/2001/XMLSchema"?>
<package format="3">
  <name>{pkg_name}</name>
  <version>0.0.0</version>
  <description>URDF description for {pkg_name} generated from Onshape</description>
  <maintainer email="user@todo.todo">user</maintainer>
  <license>Apache-2.0</license>

  <buildtool_depend>ament_cmake</buildtool_depend>
  <exec_depend>robot_state_publisher</exec_depend>
  <exec_depend>joint_state_publisher_gui</exec_depend>
  <exec_depend>rviz2</exec_depend>
  <exec_depend>xacro</exec_depend>

  <export>
    <build_type>ament_cmake</build_type>
  </export>
</package>
"""
    with open(path, "w") as f:
        f.write(content)

def generate_cmake_lists(pkg_name, path):
    content = f"""cmake_minimum_required(VERSION 3.8)
project({pkg_name})

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY urdf meshes launch rviz
  DESTINATION share/${{PROJECT_NAME}}
)

ament_package()
"""
    with open(path, "w") as f:
        f.write(content)

def generate_launch_file(pkg_name, robot_name, path):
    content = f"""import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('{pkg_name}')
    
    # Path to xacro file
    xacro_file = os.path.join(pkg_share, 'urdf', '{robot_name}.xacro')
    rviz_config = os.path.join(pkg_share, 'rviz', 'display.rviz')

    # Launch Arguments
    prefix_arg = DeclareLaunchArgument('prefix', default_value='robot_')

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{{
            'robot_description': Command(['xacro ', xacro_file, ' prefix:=', LaunchConfiguration('prefix')])
        }}]
    )

    # Joint State Publisher GUI
    joint_state_publisher = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui'
    )

    # RViz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config]
    )

    return LaunchDescription([
        prefix_arg,
        robot_state_publisher,
        joint_state_publisher,
        rviz
    ])
"""
    with open(path, "w") as f:
        f.write(content)

def generate_rviz_config(path):
    # Minimal Rviz config to see the robot
    content = """Panels:
  - Class: rviz_common/Displays
    Name: Displays
Visualization Manager:
  Class: ""
  Displays:
    - Alpha: 1
      Cell Size: 1
      Class: rviz_default_displays/Grid
      Name: Grid
      Value: true
    - Class: rviz_default_displays/RobotModel
      Description Topic:
        Value: /robot_description
      Name: RobotModel
      Visual Enabled: true
      Value: true
    - Class: rviz_default_displays/TF
      Name: TF
      Value: true
  Global Options:
    Fixed Frame: robot_base_link
    Frame Rate: 30
  Name: root
  Window Geometry:
    Height: 800
    Width: 1200
"""
    with open(path, "w") as f:
        f.write(content)

def save_ros2_xacro(robot, file_path, mesh_rel_path, default_color):
    NS = {"xacro": "http://www.ros.org/wiki/xacro"}
    root = ET.Element("robot", nsmap=NS, name=robot.name)
    
    # 1. Add Material Properties as Xacro Variables
    ET.SubElement(root, "{http://www.ros.org/wiki/xacro}property", name="material_color", value=default_color)
    
    macro = ET.SubElement(root, "{http://www.ros.org/wiki/xacro}macro", name=robot.name, params="prefix")
    prefix_str = "${prefix}"
    
    # Links
    for node, data in robot.nodes(data=True):
        link_data = data.get("data")
        if link_data is not None:
            link_xml = link_data.to_xml()
            link_xml.set("name", f"{prefix_str}{link_xml.get('name')}")
            
            # Update mesh path for ROS package path
            # Standard: meshes/[name].stl -> package://[pkg]/meshes/[name].stl
            for mesh_tag in link_xml.findall(".//mesh"):
                filename = mesh_tag.get("filename")
                if filename:
                    base_mesh = os.path.basename(filename)
                    mesh_tag.set("filename", f"package://{pkg_name}/meshes/{base_mesh}")

            # Use Xacro Variable for Material Color
            mat = link_xml.find("visual/material")
            if mat is not None:
                mat.set("name", f"{prefix_str}{mat.get('name')}")
                col = mat.find("color")
                if col is not None:
                    col.set("rgba", "${material_color}")
            
            macro.append(link_xml)

    # Joints
    for parent, child in robot.edges:
        edge_data = robot.get_edge_data(parent, child)
        joint_data = edge_data.get("data") if edge_data else None
        if joint_data is not None:
            joint_xml = joint_data.to_xml()
            joint_xml.set("name", f"{prefix_str}{joint_xml.get('name')}")
            
            parent_link = joint_xml.find("parent")
            if parent_link is not None:
                parent_link.set("link", f"{prefix_str}{parent_link.get('link')}")
                
            child_link = joint_xml.find("child")
            if child_link is not None:
                child_link.set("link", f"{prefix_str}{child_link.get('link')}")
            
            macro.append(joint_xml)

    # Add an instantiation of the macro at the end
    ET.SubElement(root, f"{{http://www.ros.org/wiki/xacro}}{robot.name}", prefix="${prefix}")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(ET.tostring(root, pretty_print=True, encoding="unicode"))

# Execute Generation
generate_package_xml(pkg_name, os.path.join(output_dir, "package.xml"))
generate_cmake_lists(pkg_name, os.path.join(output_dir, "CMakeLists.txt"))
generate_launch_file(pkg_name, name, os.path.join(output_dir, "launch", "display.launch.py"))
generate_rviz_config(os.path.join(output_dir, "rviz", "display.rviz"))

# Save the Xacro
xacro_path = os.path.join(output_dir, "urdf", f"{name}.xacro")
save_ros2_xacro(robot, xacro_path, "meshes", DEFAULT_COLOR)

# Download Meshes into the package
LOGGER.info("Downloading meshes into ROS 2 package...")
serializer = URDFSerializer()
serializer.save(
    robot, 
    os.path.join(output_dir, "urdf", f"{name}.urdf"), # Temporary URDF to trigger download
    download_assets=True, 
    mesh_dir=mesh_dir
)

# Save Kinematic Graph Image (maintained as requested)
graph_img_path = os.path.join(output_dir, "doc", f"{name}_kinematic_graph.png")
graph.show(file_name=graph_img_path)
LOGGER.info(f"Kinematic graph saved to: {graph_img_path}")

LOGGER.info(f"ROS 2 Package '{pkg_name}' generated successfully!")

# Cleanup: Remove the empty 'meshes' folder created by the toolkit's internal defaults
# This folder is created automatically before the script can redirect output to the final location
if os.path.exists("meshes") and not os.listdir("meshes"):
    os.rmdir("meshes")
    LOGGER.info("Cleaned up empty 'meshes' folder from project root.")