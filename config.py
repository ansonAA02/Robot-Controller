import logging
import os

# --- Camera Settings ---
CAMERA_ID = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
TARGET_FPS = 30

# --- MediaPipe Settings ---
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7
MAX_NUM_HANDS = 1

# --- Robot Hardware Settings ---
# Default endpoint for the robot (e.g., MQTT broker or REST API)
ROBOT_ENDPOINT = os.getenv("ROBOT_ENDPOINT", "mqtt://unitree-go2.local:1883")
# Send command frequency (seconds) to prevent network flooding
COMMAND_RATE_LIMIT = 0.5 

# --- Logging Configuration ---
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = logging.INFO
