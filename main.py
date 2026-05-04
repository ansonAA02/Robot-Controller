import cv2
import mediapipe as mp
import math
import numpy as np

class GestureRobotController:
    """
    Main class for Gesture Robot Controller.
    This class handles webcam input, hand gesture recognition, and robot command mapping.
    """
    def __init__(self):
        # Initialize MediaPipe Hands module
        self.mp_hands = mp.solutions.hands
        # Setup hands instance with confidence thresholds
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        # Initialize MediaPipe drawing utility
        self.mp_draw = mp.solutions.drawing_utils
        # Define drawing styles for a sci-fi look
        self.landmark_style = self.mp_draw.DrawingSpec(color=(0, 255, 255), thickness=2, circle_radius=2)
        self.connection_style = self.mp_draw.DrawingSpec(color=(255, 100, 0), thickness=2)
        
        # Define finger tip IDs (Thumb, Index, Middle, Ring, Pinky)
        self.tip_ids = [4, 8, 12, 16, 20]

    def get_fingers_up(self, hand_landmarks):
        """
        Detect which fingers are extended.
        Returns a list of binary values [thumb, index, middle, ring, pinky] (1 for up, 0 for down).
        """
        # List to store finger status
        fingers = []
        
        # Check Thumb: compare x coordinates for right/left hand (simplified for one hand facing camera)
        if hand_landmarks.landmark[self.tip_ids[0]].x < hand_landmarks.landmark[self.tip_ids[0] - 1].x:
            # Thumb is extended
            fingers.append(1)
        else:
            # Thumb is folded
            fingers.append(0)
            
        # Check other 4 fingers: compare y coordinates
        for id in range(1, 5):
            if hand_landmarks.landmark[self.tip_ids[id]].y < hand_landmarks.landmark[self.tip_ids[id] - 2].y:
                # Finger is extended
                fingers.append(1)
            else:
                # Finger is folded
                fingers.append(0)
                
        # Return the fingers status array
        return fingers

    def get_robot_command(self, fingers):
        """
        Map the extended fingers combination to a specific robot command.
        """
        # All fingers folded -> Stop
        if fingers == [0, 0, 0, 0, 0]:
            return "STOP", (0, 0, 255) # Red
        # All fingers extended -> Move Forward
        elif fingers == [1, 1, 1, 1, 1] or fingers == [0, 1, 1, 1, 1]:
            return "MOVE FORWARD", (0, 255, 0) # Green
        # Only index and middle extended -> Peace sign -> Move Backward
        elif fingers == [0, 1, 1, 0, 0]:
            return "MOVE BACKWARD", (0, 165, 255) # Orange
        # Only index extended -> Turn Around
        elif fingers == [0, 1, 0, 0, 0]:
            return "TURN AROUND", (255, 255, 0) # Cyan
        # Thumb and index extended (L-shape) -> Special Mode
        elif fingers == [1, 1, 0, 0, 0]:
            return "SPEED CONTROL", (255, 0, 255) # Purple
        # Default state for unrecognized gestures
        else:
            return "STANDBY", (128, 128, 128) # Gray

    def calculate_distance(self, img, p1, p2):
        """
        Calculate distance between two points (e.g., thumb tip and index tip) to control speed.
        """
        # Get image dimensions
        h, w, c = img.shape
        # Get pixel coordinates
        x1, y1 = int(p1.x * w), int(p1.y * h)
        x2, y2 = int(p2.x * w), int(p2.y * h)
        
        # Calculate Euclidean distance
        distance = math.hypot(x2 - x1, y2 - y1)
        
        # Draw a line and circles for visual feedback
        cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), 3)
        cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
        cv2.circle(img, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
        # Draw center point
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        cv2.circle(img, (cx, cy), 10, (255, 0, 255), cv2.FILLED)
        
        return distance, (cx, cy)

    def draw_hud(self, img, command_text, color, speed=0, mode="STANDARD"):
        """
        Draw a Sci-Fi Head-Up Display (HUD) on the image.
        """
        # Get image dimensions
        h, w, _ = img.shape
        
        # Draw semi-transparent background for HUD
        overlay = img.copy()
        cv2.rectangle(overlay, (10, 10), (450, 180), (0, 0, 0), -1)
        # Apply the overlay with 50% opacity
        cv2.addWeighted(overlay, 0.5, img, 0.5, 0, img)
        
        # Draw borders
        cv2.rectangle(img, (10, 10), (450, 180), color, 2)
        cv2.line(img, (10, 50), (450, 50), color, 2)
        
        # Add Jsmart Tech Logo / Title
        cv2.putText(img, 'Jsmart Embodied AI - Vision System', (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Add Command Status
        cv2.putText(img, f'CMD: {command_text}', (20, 90), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 3)
                    
        # Add Mode Status
        cv2.putText(img, f'MODE: {mode}', (20, 130), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
        
        # Add Speed Bar if applicable
        if mode == "SPEED CONTROL":
            # Map distance (approx 30 to 250) to speed percentage (0 to 100)
            speed_pct = np.interp(speed, [30, 250], [0, 100])
            # Draw Speed Bar Background
            cv2.rectangle(img, (20, 150), (420, 170), (50, 50, 50), -1)
            # Draw Speed Bar Fill
            bar_width = int(np.interp(speed_pct, [0, 100], [0, 400]))
            cv2.rectangle(img, (20, 150), (20 + bar_width, 170), color, -1)
            # Draw Speed Text
            cv2.putText(img, f'{int(speed_pct)}%', (425, 165), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    def run(self):
        """
        Start the webcam, process frames for gesture recognition, and display commands.
        """
        # Open the default webcam (0)
        cap = cv2.VideoCapture(0)
        # Set higher resolution for better visual
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        # Loop until webcam is closed or 'q' is pressed
        while cap.isOpened():
            # Read frame from webcam
            success, img = cap.read()
            # Check if frame is valid
            if not success:
                # Break the loop if reading fails
                break
            
            # Flip the image horizontally for a selfie-view display
            img = cv2.flip(img, 1)
            # Convert the BGR image to RGB for MediaPipe
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # Process the image and detect hands
            results = self.hands.process(img_rgb)
            
            # Initialize default values
            command_text = "NO SIGNAL"
            color = (0, 0, 255) # Red for no signal
            mode = "SEARCHING..."
            speed_val = 0
            
            # Check if any hand is detected
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Draw Sci-Fi hand landmarks on the image
                    self.mp_draw.draw_landmarks(
                        img, 
                        hand_landmarks, 
                        self.mp_hands.HAND_CONNECTIONS,
                        self.landmark_style,
                        self.connection_style
                    )
                    
                    # Get the status of each finger
                    fingers = self.get_fingers_up(hand_landmarks)
                    # Map fingers to a robot command
                    command_text, color = self.get_robot_command(fingers)
                    mode = "STANDARD"
                    
                    # If in speed control mode (Thumb + Index L-shape)
                    if command_text == "SPEED CONTROL":
                        mode = "SPEED CONTROL"
                        # Get landmarks for thumb tip (4) and index tip (8)
                        thumb_tip = hand_landmarks.landmark[self.tip_ids[0]]
                        index_tip = hand_landmarks.landmark[self.tip_ids[1]]
                        # Calculate distance to determine speed
                        speed_val, center = self.calculate_distance(img, thumb_tip, index_tip)
                        
                        # Add dynamic color based on speed
                        if speed_val < 50:
                            color = (0, 255, 0) # Green (Safe)
                        elif speed_val < 150:
                            color = (0, 255, 255) # Yellow (Warning)
                        else:
                            color = (0, 0, 255) # Red (Danger/Max Speed)

            # Draw the advanced HUD overlay
            self.draw_hud(img, command_text, color, speed=speed_val, mode=mode)
            
            # Show the image window
            cv2.imshow("Jsmart Embodied AI - Advanced Controller", img)
            
            # Press 'q' to exit the loop
            if cv2.waitKey(1) & 0xFF == ord('q'):
                # Break the loop
                break
                
        # Release the webcam resource
        cap.release()
        # Destroy all UI windows
        cv2.destroyAllWindows()

if __name__ == "__main__":
    # Instantiate the gesture controller
    controller = GestureRobotController()
    # Run the controller loop
    controller.run()