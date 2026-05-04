# Embodied AI Gesture Robot Controller 🤖

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.10%2B-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.14-orange)

A sci-fi themed, vision-based gesture control system designed for Embodied AI and robotic dog applications. This project translates real-time hand gestures into actionable robot commands, featuring a dynamic Head-Up Display (HUD) and continuous speed control via spatial geometry.

## ✨ Features
- **Real-time Gesture Recognition**: Utilizes Google's MediaPipe for robust hand tracking.
- **Sci-Fi HUD Interface**: A cyberpunk-style dashboard displaying live command status, operational modes, and a dynamic speed bar.
- **Continuous Speed Control**: Detects the Euclidean distance between the thumb and index finger (L-shape gesture) to dynamically adjust the robot's movement speed (0% - 100%).
- **Modular Command Mapping**: Easily extensible to integrate with physical robot APIs (e.g., Unitree Go2 via MQTT/REST API).

## 🎮 Supported Gestures
| Gesture | Command | HUD Color Indicator |
| :--- | :--- | :--- |
| **Five Fingers Extended** | `MOVE FORWARD` | 🟢 Green |
| **Fist (All fingers folded)** | `STOP` | 🔴 Red |
| **Peace Sign (Index & Middle)** | `MOVE BACKWARD` | 🟠 Orange |
| **Index Finger Only** | `TURN AROUND` | 🔵 Cyan |
| **L-Shape (Thumb & Index)** | `SPEED CONTROL` | 🟣 Purple (Dynamic based on distance) |

## 🚀 Quick Start

### 1. Prerequisites
Ensure you have Anaconda or Miniconda installed. The project relies on **Python 3.10** for MediaPipe compatibility.

### 2. Installation
Clone the repository and run the setup script:
```bash
git clone https://github.com/ansonAA02/Robot-Controller.git
cd Robot-Controller
```

### 3. Run the Demo
Simply execute the batch file. It will automatically activate the conda environment and start the application.
```cmd
.\run.bat
```
*(Press `q` on your keyboard to exit the application)*

## 🛠️ Tech Stack
- **Python**: Core logic and object-oriented design.
- **OpenCV (`cv2`)**: Image processing, webcam stream handling, and HUD rendering.
- **MediaPipe**: Machine learning pipeline for hand landmark detection.
- **NumPy & Math**: Spatial distance calculation and linear interpolation for speed mapping.

## 🛠️ Engineering Practices (Enterprise-Grade)
To demonstrate production-readiness, the codebase incorporates several software engineering best practices:
- **Modular Architecture**: Separated configuration (`config.py`) and hardware communication (`robot_client.py`) from the core vision logic.
- **Mock API Client**: Includes a `UnitreeGo2Client` class that formats and rate-limits JSON payloads for physical robot integration (e.g., via MQTT or REST).
- **Type Hinting (PEP 484)**: Comprehensive type annotations across all methods for better IDE support and static analysis.
- **Professional Logging**: Replaced standard `print()` statements with Python's `logging` module to track system initialization, hardware connection, and network payloads.
- **Fault Tolerance**: Wrapped camera initialization and inference loops in robust `try-except-finally` blocks to ensure graceful degradation and resource cleanup.
- **Performance Metrics**: Real-time FPS (Frames Per Second) calculation and monitoring directly on the HUD.

## 🤝 Application Scenario
This demo serves as a prototype for human-robot interaction within the **Embodied AI** sector. It demonstrates how lightweight, edge-deployable vision models can be used to intuitively command robotic hardware without traditional controllers.
