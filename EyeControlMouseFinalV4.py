import sys
import cv2
import mediapipe as mp
import pyautogui
import math
import time
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap, QFont
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget, QPushButton, QSlider, QMenu, QAction

# Initialize Mediapipe components for face detection and face mesh
mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils
face_detection = mp_face_detection.FaceDetection(min_detection_confidence=0.5)
face_mesh = mp.solutions.face_mesh.FaceMesh(refine_landmarks=True)

# Initialize the webcam
cam = cv2.VideoCapture(1, cv2.CAP_DSHOW)

if not cam.isOpened():
    print("❌ Camera index 0 not available")
else:
    print("✅ Camera index 0 opened")

class VideoWidget(QWidget):
    def __init__(self):
        QWidget.__init__(self)

        self.layout = QVBoxLayout(self)

        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignCenter)  # Center the video
        self.layout.addWidget(self.label)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frames)
        self.timer.start(10)

        self.blink_counter = 0
        self.right_click_flag = False
        self.start_time = time.time()
        
        self.is_stopped = False  # Add the is_stopped attribute

        # Create a "Stop" button
        self.stop_button = QPushButton('Stop', self)
        self.stop_button.setFont(QFont("Arial", 18))  # Increase font size
        self.stop_button.setFixedWidth(1200)  # Increase button width
        self.stop_button.setFixedHeight(200)  # Increase button height
        self.stop_button.clicked.connect(self.stop_tracking)
        self.layout.addWidget(self.stop_button, alignment=Qt.AlignCenter)  # Align to center

        # Create a context menu for right-click
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        self.context_menu = QMenu(self)
        self.create_context_menu_actions()
        

    def create_context_menu_actions(self):
        options = ["RC Option 1", "RC Option 2", "RC Option 3", "RC Option 4", "RC Option 5"]
        for option in options:
            action = QAction(option, self)
            action.triggered.connect(self.handle_context_option)
            self.context_menu.addAction(action)

    def show_context_menu(self, pos):
        self.context_menu.exec_(self.mapToGlobal(pos))

    def handle_context_option(self):
        action = self.sender()
        if action:
            print(f"Selected context menu option: {action.text()}")

    def update_frames(self):
        if self.is_stopped:
            sys.exit()  # Exit the program when stopped

        ret, frame = cam.read()
        if not ret:
            return

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Process the frame for face detection and landmarks
        results = face_detection.process(rgb_frame)
        nose_landmark = self.get_nose_landmark(results)

        if nose_landmark:
            self.move_mouse(nose_landmark)

        output = face_mesh.process(rgb_frame)
        frame_h, frame_w, _ = frame.shape

        if output.multi_face_landmarks:
            landmarks = output.multi_face_landmarks[0].landmark

            # Extract landmarks for right eye
            right_eye_landmarks = [landmarks[362], landmarks[398], landmarks[384], landmarks[385], landmarks[386],
                                   landmarks[387], landmarks[388], landmarks[466], landmarks[249], landmarks[390],
                                   landmarks[373], landmarks[374], landmarks[380], landmarks[381], landmarks[382]]

            # Extract landmarks for left eye
            left_eye_landmarks = [landmarks[33], landmarks[246], landmarks[161], landmarks[160], landmarks[159],
                                  landmarks[158], landmarks[157], landmarks[155], landmarks[154], landmarks[153],
                                  landmarks[145], landmarks[144], landmarks[163], landmarks[7]]

            # Calculate the distance between landmarks for both eyes
            right_distance = self.calculate_distance(right_eye_landmarks[4], right_eye_landmarks[11])
            left_distance = self.calculate_distance(left_eye_landmarks[5], left_eye_landmarks[10])

            # Draw circles around the landmarks of both eyes
            for landmark in right_eye_landmarks + left_eye_landmarks:
                x = int(landmark.x * frame_w)
                y = int(landmark.y * frame_h)
                cv2.circle(frame, (x, y), 3, (0, 255, 0), -1)

            # Display the distances on the frame
            cv2.putText(frame, f"Right Eye Distance: {right_distance:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame, f"Left Eye Distance: {left_distance:.2f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # Check for eye blinks and perform mouse clicks
            if right_distance < 0.019:
                self.blink_counter += 1
                if self.blink_counter >= 3:
                    self.right_click_flag = True
            else:
                self.blink_counter = 0
                self.right_click_flag = False

            if self.right_click_flag and time.time() - self.start_time >= 0.5:
                pyautogui.rightClick()
                time.sleep(0.5)
            elif left_distance < 0.019:
                if time.time() - self.start_time >= 0.5:
                    pyautogui.click(button='left')
                    time.sleep(0.5)

        # Draw a red circle at the location of the nose
        if nose_landmark:
            x, y = int(nose_landmark[0] * frame_w), int(nose_landmark[1] * frame_h)
            cv2.circle(frame, (x, y), 5, (255, 0, 0), -1)

        # Convert the frame to a format suitable for displaying with PyQt
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame.shape
        bytes_per_line = ch * w
        q_image = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_image)
        self.label.setPixmap(pixmap)

    def calculate_distance(self, point1, point2):
        return math.sqrt((point1.x - point2.x) ** 2 + (point1.y - point2.y) ** 2)

    def get_nose_landmark(self, results):
        if results.detections:
            for detection in results.detections:
                if detection.location_data.relative_keypoints:
                    nose_landmark = detection.location_data.relative_keypoints[mp_face_detection.FaceKeyPoint.NOSE_TIP]
                    return nose_landmark.x, nose_landmark.y
        return None

    def move_mouse(self, nose_landmark):
        screen_width, screen_height = pyautogui.size()
        x, y = int(nose_landmark[0] * screen_width), int(nose_landmark[1] * screen_height)
        pyautogui.moveTo(x, y, duration=0.1)


    def stop_tracking(self):
        self.is_stopped = True
        sys.exit()  # Exit the program when stopped

class FaceTrackingApp(QMainWindow):
    def __init__(self):
        QMainWindow.__init__(self)

        self.central_widget = VideoWidget()
        self.setCentralWidget(self.central_widget)
        self.setWindowTitle('Face Tracking App')
        self.setGeometry(100, 100, 800, 600)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = FaceTrackingApp()
    window.show()
    sys.exit(app.exec_())
