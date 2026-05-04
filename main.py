import cv2
import mediapipe as mp
import math
import numpy as np
import time
import logging
from typing import Tuple, List, Any

# Import modularized components
import config
from robot_client import UnitreeGo2Client

# Configure enterprise-grade logging
logging.basicConfig(
    level=config.LOG_LEVEL,
    format=config.LOG_FORMAT
)
logger = logging.getLogger("GestureController")

class GestureRobotController:
    """
    Enterprise-grade Gesture Robot Controller.
    Handles webcam input, hand gesture recognition, and robot command mapping with API integration.
    """
    def __init__(self) -> None:
        logger.info("Initializing AI Models and Robot Controller...")
        
        # Initialize MediaPipe Hands module
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=config.MAX_NUM_HANDS,
            min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE
        )
        
        # Initialize drawing utility with Sci-Fi styling
        self.mp_draw = mp.solutions.drawing_utils
        self.landmark_style = self.mp_draw.DrawingSpec(color=(0, 255, 255), thickness=2, circle_radius=2)
        self.connection_style = self.mp_draw.DrawingSpec(color=(255, 100, 0), thickness=2)
        
        # Finger tip IDs: [Thumb, Index, Middle, Ring, Pinky]
        self.tip_ids: List[int] = [4, 8, 12, 16, 20]
        
        # Initialize Robot Hardware Client
        self.robot = UnitreeGo2Client(endpoint=config.ROBOT_ENDPOINT)
        self.robot.connect()
        
        # State tracking to prevent network flooding
        self.last_command = ""
        self.last_command_time = 0.0

    def get_fingers_up(self, hand_landmarks: Any) -> List[int]:
        """
        Detect which fingers are extended.
        Returns a list of binary values [thumb, index, middle, ring, pinky] (1 for up, 0 for down).
        """
        fingers: List[int] = []
        
        # Check Thumb
        if hand_landmarks.landmark[self.tip_ids[0]].x < hand_landmarks.landmark[self.tip_ids[0] - 1].x:
            fingers.append(1)
        else:
            fingers.append(0)
            
        # Check other 4 fingers
        for id in range(1, 5):
            if hand_landmarks.landmark[self.tip_ids[id]].y < hand_landmarks.landmark[self.tip_ids[id] - 2].y:
                fingers.append(1)
            else:
                fingers.append(0)
                
        return fingers

    def get_robot_command(self, fingers: List[int]) -> Tuple[str, Tuple[int, int, int]]:
        """
        Map the extended fingers combination to a specific robot command and HUD color.
        """
        if fingers == [0, 0, 0, 0, 0]:
            return "STOP", (0, 0, 255) # Red
        elif fingers == [1, 1, 1, 1, 1] or fingers == [0, 1, 1, 1, 1]:
            return "MOVE FORWARD", (0, 255, 0) # Green
        elif fingers == [0, 1, 1, 0, 0]:
            return "MOVE BACKWARD", (0, 165, 255) # Orange
        elif fingers == [0, 1, 0, 0, 0]:
            return "TURN AROUND", (255, 255, 0) # Cyan
        elif fingers == [1, 1, 0, 0, 0]:
            return "SPEED CONTROL", (255, 0, 255) # Purple
        else:
            return "STANDBY", (128, 128, 128) # Gray

    def calculate_distance(self, img: np.ndarray, p1: Any, p2: Any) -> Tuple[float, Tuple[int, int]]:
        """
        Calculate Euclidean distance between two MediaPipe landmarks.
        """
        h, w, _ = img.shape
        x1, y1 = int(p1.x * w), int(p1.y * h)
        x2, y2 = int(p2.x * w), int(p2.y * h)
        
        distance = math.hypot(x2 - x1, y2 - y1)
        
        # Visual feedback
        cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), 3)
        cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
        cv2.circle(img, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        cv2.circle(img, (cx, cy), 10, (255, 0, 255), cv2.FILLED)
        
        return distance, (cx, cy)

    def draw_hud(self, img: np.ndarray, command_text: str, color: Tuple[int, int, int], 
                 speed: float = 0, mode: str = "STANDARD", fps: int = 0) -> None:
        """
        Render a Sci-Fi Head-Up Display (HUD) overlay.
        """
        overlay = img.copy()
        cv2.rectangle(overlay, (10, 10), (450, 180), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5, img, 0.5, 0, img)
        
        cv2.rectangle(img, (10, 10), (450, 180), color, 2)
        cv2.line(img, (10, 50), (450, 50), color, 2)
        
        # Titles and Status
        cv2.putText(img, 'Jsmart Embodied AI - Vision System', (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(img, f'CMD: {command_text}', (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 3)
        cv2.putText(img, f'MODE: {mode}', (20, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
        
        # System Metrics (FPS)
        cv2.putText(img, f'FPS: {fps}', (350, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Speed Bar
        if mode == "SPEED CONTROL":
            speed_pct = np.interp(speed, [30, 250], [0, 100])
            cv2.rectangle(img, (20, 150), (420, 170), (50, 50, 50), -1)
            bar_width = int(np.interp(speed_pct, [0, 100], [0, 400]))
            cv2.rectangle(img, (20, 150), (20 + bar_width, 170), color, -1)
            cv2.putText(img, f'{int(speed_pct)}%', (425, 165), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    def run(self) -> None:
        """
        Main loop for capturing video, processing AI inference, and sending commands.
        """
        try:
            cap = cv2.VideoCapture(config.CAMERA_ID)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
            
            if not cap.isOpened():
                logger.error("Failed to open webcam.")
                return
                
            logger.info("System Ready. Starting camera feed...")
            p_time = 0.0 # Previous time for FPS
            
            while True:
                success, img = cap.read()
                if not success:
                    logger.warning("Failed to read frame from camera. Retrying...")
                    continue
                
                img = cv2.flip(img, 1)
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                results = self.hands.process(img_rgb)
                
                command_text = "NO SIGNAL"
                color = (0, 0, 255)
                mode = "SEARCHING..."
                speed_val = 0.0
                speed_pct = 0
                
                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        self.mp_draw.draw_landmarks(
                            img, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                            self.landmark_style, self.connection_style
                        )
                        
                        fingers = self.get_fingers_up(hand_landmarks)
                        command_text, color = self.get_robot_command(fingers)
                        mode = "STANDARD"
                        
                        if command_text == "SPEED CONTROL":
                            mode = "SPEED CONTROL"
                            thumb_tip = hand_landmarks.landmark[self.tip_ids[0]]
                            index_tip = hand_landmarks.landmark[self.tip_ids[1]]
                            speed_val, _ = self.calculate_distance(img, thumb_tip, index_tip)
                            speed_pct = int(np.interp(speed_val, [30, 250], [0, 100]))
                            
                            if speed_val < 50: color = (0, 255, 0)
                            elif speed_val < 150: color = (0, 255, 255)
                            else: color = (0, 0, 255)

                # Transmit command to robot API (with rate limiting to avoid flooding)
                current_time = time.time()
                if (command_text != self.last_command) or (current_time - self.last_command_time > config.COMMAND_RATE_LIMIT):
                    if command_text != "NO SIGNAL":
                        self.robot.send_command(command=command_text, speed=speed_pct)
                        self.last_command = command_text
                        self.last_command_time = current_time

                # Calculate FPS
                c_time = time.time()
                fps = int(1 / (c_time - p_time)) if (c_time - p_time) > 0 else 0
                p_time = c_time
                
                # Render HUD
                self.draw_hud(img, command_text, color, speed=speed_val, mode=mode, fps=fps)
                
                cv2.imshow("Jsmart Embodied AI - Enterprise Controller", img)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    logger.info("Shutdown signal received. Exiting...")
                    break
                    
        except Exception as e:
            logger.error(f"Critical error occurred: {e}", exc_info=True)
        finally:
            if 'cap' in locals() and cap.isOpened():
                cap.release()
            cv2.destroyAllWindows()
            logger.info("System gracefully shut down.")

if __name__ == "__main__":
    controller = GestureRobotController()
    controller.run()