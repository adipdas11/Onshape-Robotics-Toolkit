# Onshape Robotics Toolkit - URDF & ROS 2 Package Generator

This project automates the conversion of Onshape assemblies into high-quality URDF and ROS 2 description packages. It handles name cleaning, material assignment, and mesh management automatically.

## Prerequisites

- [uv](https://github.com/astral-sh/uv) - Fast Python package manager.
- Onshape API Keys (Access Key & Secret Key).

## Setup

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd Onshape-Robotics-Toolkit
   ```

2. **Install dependencies:**
   ```bash
   uv sync
   ```

3. **Configure API Keys:**
   Create a `key.env` file in the root directory and add your Onshape credentials:
   ```env
   ONSHAPE_API_ACCESS_KEY=your_access_key
   ONSHAPE_API_SECRET_KEY=your_secret_key
   ```

## Usage

Run the conversion script:
```bash
uv run onshape-urdf/urdf.py
```

## Features

- **Automated ROS 2 Package**: Generates a complete `[robot]_description` package including `package.xml`, `CMakeLists.txt`, and `launch/`.
- **ROS 2 Prefixed Xacro**: Generates a macro-based Xacro with prefix support, ready for multi-robot systems.
- **Name Cleaning**: Automatically removes instance suffixes like `_1` from parts and joints.
- **Mesh Management**: Downloads and organizes STL files into the ROS 2 package structure.
- **Visualization**: Includes a `display.launch.py` to view the robot in RViz with joint sliders.

## Generated Output

After running the script, you will find:
- `xarm5_description/`: A fully buildable ROS 2 package.
- `xarm5_description/doc/`: Kinematic graph image of the robot.
- `xarm5_description/launch/`: ROS 2 launch files.
- `xarm5_description/urdf/`: ROS 2 compatible Xacro.
- `xarm5_description/meshes/`: STL files for the robot.
- `xarm5_description/rviz/`: Preconfigured RViz display.
