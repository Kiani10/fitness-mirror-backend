# from flask import Flask, Response, Blueprint, jsonify, request
# from flask_cors import CORS
# import cv2
# import mediapipe as mp
# import numpy as np
# import threading
# import time
# from atexit import register

# # Assuming models.fitness_model is still relevant for your Windows environment
# # from models.fitness_model import StudentImages

# # Create a Blueprint for exercise-related routes
# exercise_bp = Blueprint("exercise", __name__)

# # --- MediaPipe Initialization ---
# # Initialize MediaPipe Pose for real-time pose estimation.
# # static_image_mode=False: Optimizes for video streams.
# # model_complexity=1: Uses a general-purpose pose detection model.
# # enable_segmentation=False: No need for foreground segmentation in this app.
# # min_detection_confidence=0.5: Minimum confidence for a pose detection to be considered valid.
# mp_pose = mp.solutions.pose
# pose = mp_pose.Pose(static_image_mode=False, model_complexity=1, enable_segmentation=False, min_detection_confidence=0.5)
# # Initialize MediaPipe drawing utilities for visualizing landmarks.
# mp_drawing = mp.solutions.drawing_utils

# # --- Global Camera and Streaming Variables ---
# camera = None  # OpenCV VideoCapture object for the webcam
# initialized = False  # Flag to indicate if the camera is successfully initialized
# output_frame = None  # Stores the latest frame captured from the camera
# lock = threading.Lock()  # A lock to safely access 'output_frame' from multiple threads


# current_session_firebase_uid = None
# session_uid_lock = threading.Lock() 

# # --- Exercise Tracking State Variables ---
# squat_total = 0       # Total number of squats detected
# squat_correct = 0     # Number of correctly performed squats
# squat_incorrect = 0   # Number of incorrectly performed squats

# pushup_total = 0      # Total number of push-ups detected
# pushup_correct = 0    # Number of correctly performed push-ups
# pushup_incorrect = 0  # Number of incorrectly performed push-ups

# position = None       # Tracks the current phase of an exercise (e.g., "up" or "down")
# last_feedback = ""    # Stores the last feedback message given to avoid repetition
# streaming = False     # Flag to control the video streaming (True when stream is active)
# exercise_mode = "squat" # Current exercise mode ("squat" or "pushup")
# threshold = 0.5       # Minimum visibility threshold for MediaPipe landmarks

# # --- Camera Initialization Function ---
# def initialize_camera():
#     """
#     Initializes the webcam using OpenCV's VideoCapture.
#     Attempts to open the default webcam (index 0).
#     Sets the camera resolution (optional).
#     """
#     global camera, initialized
#     # If a camera instance already exists, release it to prevent resource conflicts.
#     if camera:
#         camera.release()
#         camera = None
#     try:
#         # Try to open the default webcam (index 0). Change to 1, 2, etc., if you have multiple cameras.
#         camera = cv2.VideoCapture(0)
#         if not camera.isOpened():
#             raise IOError("Cannot open webcam. Please check if it's connected and not in use.")

#         # Optionally, set camera resolution for better performance or specific requirements.
#         # Ensure these resolutions are supported by your camera.
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

#         initialized = True
#         print("Camera initialized successfully.")
#         return camera
#     except Exception as e:
#         print(f"Error initializing camera: {e}")
#         if camera:
#             camera.release() # Ensure camera is released on error
#         camera = None
#         initialized = False
#         return None

# # Initialize the camera when the application starts
# camera = initialize_camera()

# # --- Cleanup Function ---
# def cleanup():
#     """
#     Ensures camera and MediaPipe resources are properly released when the application exits.
#     Registered with atexit to run automatically on shutdown.
#     """
#     global camera, pose
#     print("Cleaning up resources...")
#     if camera is not None:
#         camera.release()  # Release the OpenCV camera resource
#         print("Camera released.")
#     if pose is not None:
#         pose.close() # Close the MediaPipe pose processor
#         print("Pose processor closed.")

# # Register the cleanup function to be called automatically when the program exits
# register(cleanup)

# # --- Angle Calculation Utility ---
# def calculate_angle(a, b, c):
#     """
#     Calculates the angle (in degrees) between three 2D points (a, b, c),
#     with 'b' being the vertex of the angle.
#     Used for determining joint angles (e.g., knee, elbow, hip).
#     """
#     a, b, c = np.array(a), np.array(b), np.array(c)

#     # Vectors from point B to A, and B to C
#     ba = a - b
#     bc = c - b

#     # Calculate the cosine of the angle using the dot product formula
#     cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
#     # Clip the cosine value to the range [-1.0, 1.0] to avoid issues with floating point inaccuracies
#     # that could lead to arccos returning NaN for values slightly outside this range.
#     angle = np.degrees(np.arccos(np.clip(cosine_angle, -1.0, 1.0)))
#     return angle

# # --- Frame Capture Thread ---
# def capture_frames():
#     """
#     Continuously captures frames from the webcam in a separate thread.
#     Stores the latest frame in 'output_frame' protected by a lock.
#     """
#     global output_frame, streaming
#     while True:
#         # Only capture frames if streaming is enabled and camera is ready
#         if not streaming or camera is None or not initialized:
#             time.sleep(0.1) # Wait a bit if not streaming or camera isn't ready
#             continue
#         try:
#             # Read a frame from the webcam. 'ret' is a boolean indicating success.
#             ret, frame = camera.read()
#             if not ret:
#                 print("Failed to grab frame from camera. Reattempting...")
#                 # Consider re-initializing camera here if multiple failures occur
#                 time.sleep(0.1)
#                 continue
#             with lock: # Acquire lock to safely update the shared output_frame
#                 output_frame = frame
#         except Exception as e:
#             print(f"Error capturing frame: {e}")
#             break # Exit the loop on critical error

# # Start the frame capture thread as a daemon (will exit when main program exits)
# capture_thread = threading.Thread(target=capture_frames, daemon=True)
# capture_thread.start()

# # --- Frame Generation for Streaming ---
# def generate_frames():
#     """
#     Processes video frames for pose estimation, exercise tracking, and feedback.
#     Yields JPEG encoded frames for Flask's streaming response.
#     """
#     global output_frame, squat_total, squat_correct, squat_incorrect, \
#            pushup_total, pushup_correct, pushup_incorrect, \
#            position, last_feedback, streaming, exercise_mode

#     while streaming: # Continue streaming as long as the 'streaming' flag is True
#         with lock: # Acquire lock to safely access the shared output_frame
#             if output_frame is None:
#                 continue # Skip if no frame is available yet
#             frame = output_frame.copy() # Work on a copy to avoid modifying the original

#         # Flip the frame horizontally for a mirror effect (common for webcams)
#         frame = cv2.flip(frame, 1)
#         # Convert the frame from BGR (OpenCV default) to RGB (MediaPipe requirement)
#         frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#         # Process the frame with MediaPipe Pose to get landmarks
#         results = pose.process(frame_rgb)
#         # Convert the frame back to BGR for OpenCV drawing functions
#         frame = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

#         feedback = ""
#         color = (0, 0, 255) # Default color (Red for incorrect/neutral)

#         # Check if pose landmarks were detected
#         if results.pose_landmarks:
#             landmarks = results.pose_landmarks.landmark
#             h, w, _ = frame.shape # Get frame dimensions

#             # --- Squat Tracking Logic ---
#             if exercise_mode == "squat":
#                 # Define key points for squat analysis
#                 # CORRECTED TYPO: PoseLandlandmk -> PoseLandmark
#                 hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
#                        landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
#                 knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
#                         landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)
#                 ankle = (landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].y * h)
#                 shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)

#                 # Check if all necessary landmarks are visible enough
#                 if not all([landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold]):
#                     feedback = "Not all landmarks visible for squat tracking"
#                 else:
#                     # Calculate angles for knee and hip
#                     knee_angle = calculate_angle(hip, knee, ankle)
#                     hip_angle = calculate_angle(shoulder, hip, knee)

#                     # Squat state machine: Detect "down" and "up" positions
#                     if knee_angle < 90 and position != "down":
#                         position = "down" # User is in the bottom of the squat
#                     elif knee_angle > 160 and position == "down":
#                         position = "up" # User returned to the top position
#                         squat_total += 1 # Increment total squat count
#                         # Define conditions for correct squat posture
#                         correct_posture = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
#                         if correct_posture:
#                             squat_correct += 1
#                         else:
#                             squat_incorrect += 1

#                     # Provide real-time feedback based on angles
#                     if knee_angle > 160:
#                         feedback += "Squat down more! "
#                     elif knee_angle < 80:
#                         feedback += "Stand up more! "
#                     if hip_angle < 80:
#                         feedback += "Keep back straight! "
#                     elif hip_angle > 160:
#                         feedback += "Lower your hips! "

#                     # Set color for landmarks based on posture correctness
#                     correct_posture = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
#                     color = (0, 255, 0) if correct_posture else (0, 0, 255) # Green for correct, Red for incorrect

#                     # Display squat counts and angles on the frame
#                     cv2.putText(frame, f'Squats Total: {squat_total}', (50, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Correct: {squat_correct}', (50, 80),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
#                     cv2.putText(frame, f'Incorrect: {squat_incorrect}', (50, 110),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                     cv2.putText(frame, f'Knee Angle: {int(knee_angle)}', (50, 140),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#             # --- Push-up Tracking Logic ---
#             elif exercise_mode == "pushup":
#                 # Define key points for push-up analysis
#                 # CORRECTED TYPO: PoseLandlandmk -> PoseLandmark
#                 shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)
#                 elbow = (landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y * h)
#                 wrist = (landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y * h)
#                 hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
#                        landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
#                 knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
#                         landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)

#                 # Check if all necessary landmarks are visible enough
#                 if not all([landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold]):
#                     feedback = "Not all landmarks visible for push-up tracking"
#                 else:
#                     # Calculate angles for elbow and hip
#                     elbow_angle = calculate_angle(shoulder, elbow, wrist)
#                     hip_angle = calculate_angle(shoulder, hip, knee) # For body alignment

#                     # Push-up state machine: Detect "down" and "up" positions
#                     if elbow_angle < 90 and position != "down":
#                         position = "down" # User is in the bottom of the push-up
#                     elif elbow_angle > 160 and position == "down":
#                         position = "up" # User returned to the top position
#                         pushup_total += 1 # Increment total push-up count
#                         # Define conditions for correct push-up posture (elbow straight and body relatively straight)
#                         correct_posture = (elbow_angle > 160) and (160 < hip_angle < 180) # Hip angle close to 180 means straight body
#                         if correct_posture:
#                             pushup_correct += 1
#                         else:
#                             pushup_incorrect += 1

#                     # Provide real-time feedback based on angles
#                     if elbow_angle > 160 and (160 < hip_angle < 180):
#                         feedback = "Good posture!"
#                         color = (0, 255, 0) # Green for good posture
#                     else:
#                         feedback = "Adjust your posture"
#                         color = (0, 0, 255) # Red for incorrect posture

#                     # Display push-up counts and angles on the frame
#                     cv2.putText(frame, f'Push-ups Total: {pushup_total}', (50, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Correct: {pushup_correct}', (50, 80),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
#                     cv2.putText(frame, f'Incorrect: {pushup_incorrect}', (50, 110),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                     cv2.putText(frame, f'Elbow Angle: {int(elbow_angle)}', (50, 140),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#             # Draw MediaPipe landmarks and connections on the frame
#             mp_drawing.draw_landmarks(
#                 frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
#                 mp_drawing.DrawingSpec(color=color, thickness=2, circle_radius=3), # Use dynamic color for points
#                 mp_drawing.DrawingSpec(color=color, thickness=2, circle_radius=3)  # Use dynamic color for connections
#             )
#             # Display general feedback and current mode
#             cv2.putText(frame, feedback, (50, 200),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
#             cv2.putText(frame, f'Mode: {exercise_mode.capitalize()}', (50, 250),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#         # Update last_feedback to prevent constant re-display of the same message
#         if feedback and feedback != last_feedback:
#             last_feedback = feedback

#         # Encode the processed frame as JPEG for streaming over HTTP
#         ret, buffer = cv2.imencode('.jpg', frame)
#         if not ret:
#             continue # If encoding fails, skip this frame
#         frame = buffer.tobytes()

#         # Yield the frame in a multipart response format
#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

# # --- Flask Routes (API Endpoints) ---

# @exercise_bp.route("/start-stream", methods=["GET"])
# def start_stream():
#     """
#     API endpoint to start the video stream from the webcam.
#     If the camera is not initialized, it attempts to initialize it.
#     Returns a multipart/x-mixed-replace response for video streaming.
#     """
#     global streaming, camera, initialized
#     if not initialized or camera is None:
#         camera = initialize_camera() # Attempt to re-initialize if not ready
#         if camera is None:
#             # Return an error if camera initialization fails
#             return {"error": "Failed to initialize camera. Check connections and permissions."}, 500
#     streaming = True # Set streaming flag to True to start frame generation
#     # Return a Flask Response object with the generator function
#     return Response(generate_frames(),
#                     mimetype='multipart/x-mixed-replace; boundary=frame')

# @exercise_bp.route("/stop-stream", methods=["GET"])
# def stop_stream():
#     """
#     API endpoint to stop the video stream.
#     Resets the exercise counts for the current mode and returns them.
#     """
#     global streaming, squat_total, squat_correct, squat_incorrect, \
#            pushup_total, pushup_correct, pushup_incorrect
#     streaming = False # Set streaming flag to False to stop frame generation

#     response = {"message": "Stream stopped successfully."}
#     # Return counts based on the exercise mode that was active
#     if exercise_mode == "squat":
#         response["squat_counts"] = {
#             "total": squat_total,
#             "correct": squat_correct,
#             "incorrect": squat_incorrect
#         }
#         # Reset squat counts after stopping the stream
#         squat_total = 0
#         squat_correct = 0
#         squat_incorrect = 0
#     elif exercise_mode == "pushup":
#         response["pushup_counts"] = {
#             "total": pushup_total,
#             "correct": pushup_correct,
#             "incorrect": pushup_incorrect
#         }
#         # Reset push-up counts after stopping the stream
#         pushup_total = 0
#         pushup_correct = 0
#         pushup_incorrect = 0
#     return response, 200 # Return the counts and a 200 OK status

# @exercise_bp.route("/set-mode/<mode>", methods=["GET"])
# def set_mode(mode):
#     """
#     API endpoint to set the exercise tracking mode.
#     Valid modes are "squat" and "pushup".
#     Resets counts of the *other* exercise when switching modes.
#     """
#     global exercise_mode, squat_total, squat_correct, squat_incorrect, \
#            pushup_total, pushup_correct, pushup_incorrect, position

#     # Validate the requested mode
#     if mode in ["squat", "pushup"]:
#         exercise_mode = mode # Update the global exercise mode
#         position = None # Reset position tracking for the new exercise
#         # Reset counts for the exercise that is NOT the current mode
#         if mode == "squat":
#             pushup_total = 0
#             pushup_correct = 0
#             pushup_incorrect = 0
#         else: # mode == "pushup"
#             squat_total = 0
#             squat_correct = 0
#             squat_incorrect = 0
#         return {"message": f"Exercise mode set to '{mode}'."}, 200
#     # Return an error for invalid modes
#     return {"error": "Invalid mode. Please use 'squat' or 'pushup'."}, 400
# @exercise_bp.route("/set_session_uid", methods=["POST"])
# def set_session_uid():
#     global current_session_firebase_uid
#     data = request.get_json()
#     uid = data.get('firebaseUid')

#     if not uid:
#         return jsonify({"error": "firebaseUid is required"}), 400

#     with session_uid_lock: # Protect access to the global variable
#         current_session_firebase_uid = uid
#     print(f"Backend global UID set to: {current_session_firebase_uid}")
#     return jsonify({"message": f"Session UID set to {uid}"}), 200















# import sys
# import json
# import cv2
# import numpy as np
# import face_recognition
# import os

# ENCODINGS_FILE = os.path.join('assets','files','encodings.json')

# def load_known_encodings(guid, tolerance=0.6):
#     """
#     Returns a list of numpy arrays for that GUID.
#     """
#     if not os.path.exists(ENCODINGS_FILE):
#         print("Encodings file not found.")
#         return []
#     with open(ENCODINGS_FILE, 'r') as f:
#         data = json.load(f)

#     if guid not in data:
#         print(f"No encodings for GUID={guid}")
#         return []

#     # each entry is a list of 128 floats
#     return [np.array(vec) for vec in data[guid]]

# def recognize_live(guid, tolerance=0.6):
#     known = load_known_encodings(guid)
#     if not known:
#         return

#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         print("Cannot open camera")
#         return

#     print("Press 'q' to quit.")
#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         # resize frame for speed, but keep copy for display
#         small = cv2.resize(frame, (0,0), fx=0.25, fy=0.25)
#         small_rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

#         # detect faces and encodings
#         boxes  = face_recognition.face_locations(small_rgb)
#         encs   = face_recognition.face_encodings(small_rgb, boxes)

#         for (top, right, bottom, left), face_enc in zip(boxes, encs):
#             # scale back up
#             t, r, b, l = [v*4 for v in (top, right, bottom, left)]

#             # compare to known
#             matches = face_recognition.compare_faces(known, face_enc, tolerance=tolerance)
#             color   = (0,255,0) if any(matches) else (0,0,255)

#             # draw box
#             cv2.rectangle(frame, (l,t), (r,b), color, 2)

#         cv2.imshow('Live Recognition', frame)
#         if cv2.waitKey(1) & 0xFF == ord('q'):
#             break

#     cap.release()
#     cv2.destroyAllWindows()



import sys
import json
import cv2
import numpy as np
import face_recognition
import os
import mediapipe as mp
import threading
import time
from atexit import register
from flask import Flask, Response, Blueprint, jsonify, request
from flask_cors import CORS

# --- Face Recognition Constants ---
ENCODINGS_FILE = os.path.join('assets', 'files', 'encodings.json')

# --- Face Recognition Functions ---
def load_known_encodings(guid, tolerance=0.6):
    """
    Returns a list of numpy arrays for that GUID.
    """
    if not os.path.exists(ENCODINGS_FILE):
        print("Encodings file not found.")
        return []
    with open(ENCODINGS_FILE, 'r') as f:
        data = json.load(f)

    if guid not in data:
        print(f"No encodings for GUID={guid}")
        return []

    # each entry is a list of 128 floats
    return [np.array(vec) for vec in data[guid]]

# Create a Blueprint for exercise-related routes
exercise_bp = Blueprint("exercise", __name__)

# --- MediaPipe Initialization ---
mp_pose = mp.solutions.pose
pose = mp_pose.Pose(static_image_mode=False, model_complexity=1, enable_segmentation=False, min_detection_confidence=0.5)
mp_drawing = mp.solutions.drawing_utils

# --- Global Camera and Streaming Variables ---
camera = None
initialized = False
output_frame = None
lock = threading.Lock()

current_session_firebase_uid = None
session_uid_lock = threading.Lock() 

# --- Exercise Tracking State Variables ---
squat_total = 0
squat_correct = 0
squat_incorrect = 0

pushup_total = 0
pushup_correct = 0
pushup_incorrect = 0

position = None
last_feedback = ""
streaming = False
exercise_mode = "squat"
threshold = 0.5

# --- Camera Initialization Function ---
def initialize_camera():
    global camera, initialized
    if camera:
        camera.release()
        camera = None
    try:
        camera = cv2.VideoCapture(1)
        if not camera.isOpened():
            raise IOError("Cannot open webcam. Please check if it's connected and not in use.")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        initialized = True
        print("Camera initialized successfully.")
        return camera
    except Exception as e:
        print(f"Error initializing camera: {e}")
        if camera:
            camera.release()
        camera = None
        initialized = False
        return None

camera = initialize_camera()

# --- Cleanup Function ---
def cleanup():
    global camera, pose
    print("Cleaning up resources...")
    if camera is not None:
        camera.release()
        print("Camera released.")
    if pose is not None:
        pose.close()
        print("Pose processor closed.")

register(cleanup)

# --- Angle Calculation Utility ---
def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)

    ba = a - b
    bc = c - b

    cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
    angle = np.degrees(np.arccos(np.clip(cosine_angle, -1.0, 1.0)))
    return angle

# --- Frame Capture Thread ---
def capture_frames():
    global output_frame, streaming
    while True:
        if not streaming or camera is None or not initialized:
            time.sleep(0.1)
            continue
        try:
            ret, frame = camera.read()
            if not ret:
                print("Failed to grab frame from camera. Reattempting...")
                time.sleep(0.1)
                continue
            with lock:
                output_frame = frame
        except Exception as e:
            print(f"Error capturing frame: {e}")
            break

capture_thread = threading.Thread(target=capture_frames, daemon=True)
capture_thread.start()

# # --- Frame Generation for Streaming ---
# def generate_frames():
#     global output_frame, squat_total, squat_correct, squat_incorrect, \
#            pushup_total, pushup_correct, pushup_incorrect, \
#            position, last_feedback, streaming, exercise_mode, current_session_firebase_uid

#     known_encodings = []
#     if current_session_firebase_uid:
#         known_encodings = load_known_encodings(current_session_firebase_uid)

#     while streaming:
#         with lock:
#             if output_frame is None:
#                 continue
#             frame = output_frame.copy()

#         frame = cv2.flip(frame, 1)
#         frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

#         # --- Face Detection and Recognition ---
#         face_detected = False
#         face_color = (0, 0, 255) # Default to red (unrecognized/no UID)
#         if current_session_firebase_uid:
#             small_frame_rgb = cv2.resize(frame_rgb, (0, 0), fx=0.25, fy=0.25)
#             boxes = face_recognition.face_locations(small_frame_rgb)
#             encs = face_recognition.face_encodings(small_frame_rgb, boxes)

#             for (top, right, bottom, left), face_enc in zip(boxes, encs):
#                 t, r, b, l = [v * 4 for v in (top, right, bottom, left)]

#                 matches = face_recognition.compare_faces(known_encodings, face_enc, tolerance=0.6)
                
#                 if any(matches):
#                     face_color = (0, 255, 0) # Green for recognized
#                     face_detected = True
#                 else:
#                     face_color = (0, 0, 255) # Red for unrecognized (even with UID)

#                 cv2.rectangle(frame, (l, t), (r, b), face_color, 2)
#         else: # If no current_session_firebase_uid is set, just detect and draw red.
#             small_frame_rgb = cv2.resize(frame_rgb, (0, 0), fx=0.25, fy=0.25)
#             boxes = face_recognition.face_locations(small_frame_rgb)
#             for (top, right, bottom, left) in boxes:
#                 t, r, b, l = [v * 4 for v in (top, right, bottom, left)]
#                 cv2.rectangle(frame, (l, t), (r, b), (0, 0, 255), 2) # Always red if no UID to match against

#         # --- Pose Estimation and Exercise Tracking ---
#         results = pose.process(frame_rgb)
#         frame = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        
#         feedback = ""
#         pose_line_color = (0, 0, 255) # Default color for pose lines (Red for incorrect/neutral)

#         if results.pose_landmarks:
#             landmarks = results.pose_landmarks.landmark
#             h, w, _ = frame.shape

#             if exercise_mode == "squat":
#                 hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
#                        landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
#                 knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
#                         landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)
#                 ankle = (landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].y * h)
#                 shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)

#                 if not all([landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold]):
#                     feedback = "Not all landmarks visible for squat tracking"
#                 else:
#                     knee_angle = calculate_angle(hip, knee, ankle)
#                     hip_angle = calculate_angle(shoulder, hip, knee)

#                     if knee_angle < 90 and position != "down":
#                         position = "down"
#                     elif knee_angle > 160 and position == "down":
#                         position = "up"
#                         squat_total += 1
#                         correct_posture = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
#                         if correct_posture:
#                             squat_correct += 1
#                         else:
#                             squat_incorrect += 1

#                     if knee_angle > 160:
#                         feedback += "Squat down more! "
#                     elif knee_angle < 80:
#                         feedback += "Stand up more! "
#                     if hip_angle < 80:
#                         feedback += "Keep back straight! "
#                     elif hip_angle > 160:
#                         feedback += "Lower your hips! "

#                     correct_posture = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
#                     pose_line_color = (0, 255, 0) if correct_posture else (0, 0, 255)

#                     cv2.putText(frame, f'Squats Total: {squat_total}', (50, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Correct: {squat_correct}', (50, 80),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
#                     cv2.putText(frame, f'Incorrect: {squat_incorrect}', (50, 110),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                     cv2.putText(frame, f'Knee Angle: {int(knee_angle)}', (50, 140),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#             elif exercise_mode == "pushup":
#                 shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)
#                 elbow = (landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x * w, # Corrected typo here
#                          landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y * h) # And here
#                 wrist = (landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y * h)
#                 hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
#                        landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
#                 knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
#                         landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)

#                 if not all([landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold]):
#                     feedback = "Not all landmarks visible for push-up tracking"
#                 else:
#                     elbow_angle = calculate_angle(shoulder, elbow, wrist)
#                     hip_angle = calculate_angle(shoulder, hip, knee)

#                     if elbow_angle < 90 and position != "down":
#                         position = "down"
#                     elif elbow_angle > 160 and position == "down":
#                         position = "up"
#                         pushup_total += 1
#                         correct_posture = (elbow_angle > 160) and (160 < hip_angle < 180)
#                         if correct_posture:
#                             pushup_correct += 1
#                         else:
#                             pushup_incorrect += 1

#                     if elbow_angle > 160 and (160 < hip_angle < 180):
#                         feedback = "Good posture!"
#                         pose_line_color = (0, 255, 0)
#                     else:
#                         feedback = "Adjust your posture"
#                         pose_line_color = (0, 0, 255)

#                     cv2.putText(frame, f'Push-ups Total: {pushup_total}', (50, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Correct: {pushup_correct}', (50, 80),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
#                     cv2.putText(frame, f'Incorrect: {pushup_incorrect}', (50, 110),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                     cv2.putText(frame, f'Elbow Angle: {int(elbow_angle)}', (50, 140),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#             mp_drawing.draw_landmarks(
#                 frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
#                 mp_drawing.DrawingSpec(color=pose_line_color, thickness=2, circle_radius=3),
#                 mp_drawing.DrawingSpec(color=pose_line_color, thickness=2, circle_radius=3)
#             )
#             cv2.putText(frame, feedback, (50, 200),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, pose_line_color, 2)
#             cv2.putText(frame, f'Mode: {exercise_mode.capitalize()}', (50, 250),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
#         # Display face detection status
#         # This text now applies whether a UID is set or not.
#         if current_session_firebase_uid:
#             face_status_text = "Face Recognized" if face_detected else "Face Not Recognized"
#         else:
#             face_status_text = "Face Detected (No UID)" if boxes else "No Face Detected" # Show if a face is just detected
#             face_color = (0, 0, 255) if boxes else (255, 255, 255) # Red if detected without UID, white if no face

#         cv2.putText(frame, face_status_text, (frame.shape[1] - 300, 50),
#                     cv2.FONT_HERSHEY_SIMPLEX, 1, face_color, 2)

#         if feedback and feedback != last_feedback:
#             last_feedback = feedback

#         ret, buffer = cv2.imencode('.jpg', frame)
#         if not ret:
#             continue
#         frame = buffer.tobytes()

#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
# --- Frame Generation for Streaming ---
# def generate_frames():
#     global output_frame, squat_total, squat_correct, squat_incorrect, \
#            pushup_total, pushup_correct, pushup_incorrect, \
#            position, last_feedback, streaming, exercise_mode, current_session_firebase_uid

#     known_encodings = []
#     if current_session_firebase_uid:
#         # Load known encodings only if a UID is available for matching
#         known_encodings = load_known_encodings(current_session_firebase_uid)

#     while streaming:
#         with lock:
#             if output_frame is None:
#                 continue
#             frame = output_frame.copy()

#         frame = cv2.flip(frame, 1) # Flip horizontally for mirror effect
#         frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

#         # --- Face Detection and Recognition ---
#         face_status_text = "No Face Detected"
#         face_color = (255, 255, 255) # Default to white (no face detected)

#         # Always detect faces first
#         small_frame_rgb = cv2.resize(frame_rgb, (0, 0), fx=0.25, fy=0.25)
#         boxes = face_recognition.face_locations(small_frame_rgb)
#         encs = face_recognition.face_encodings(small_frame_rgb, boxes)

#         if boxes: # If any faces are detected
#             face_detected_in_frame = False
            
#             for (top, right, bottom, left), face_enc in zip(boxes, encs):
#                 # Scale back up face locations
#                 t, r, b, l = [v * 4 for v in (top, right, bottom, left)]

#                 if current_session_firebase_uid and known_encodings:
#                     # Attempt to compare only if UID is set and encodings are loaded
#                     matches = face_recognition.compare_faces(known_encodings, face_enc, tolerance=0.6)
                    
#                     if any(matches):
#                         face_color = (0, 255, 0) # Green for recognized
#                         face_status_text = "Face Recognized"
#                         face_detected_in_frame = True
#                     else:
#                         face_color = (0, 0, 255) # Red for unrecognized (even with UID)
#                         face_status_text = "Face Not Recognized"
#                         face_detected_in_frame = True # A face was detected, just not recognized
#                 else:
#                     # If no UID for recognition, just detect and draw red
#                     face_color = (0, 0, 255) # Red for detected but not matching against a known UID
#                     face_status_text = "Face Detected (No UID)"
#                     face_detected_in_frame = True

#                 # Draw the rectangle with the determined color
#                 cv2.rectangle(frame, (l, t), (r, b), face_color, 2)
            
#             # If a face was detected and processed, the text will reflect its status
#             # Otherwise, it remains "No Face Detected" (initial state or if boxes is empty)
#             if not face_detected_in_frame:
#                 face_status_text = "No Face Detected"
#                 face_color = (255, 255, 255) # White if no face found

#         # --- Pose Estimation and Exercise Tracking ---
#         results = pose.process(frame_rgb) # Process the RGB frame for pose estimation
#         frame = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR) # Convert back to BGR for drawing in OpenCV
        
#         feedback = ""
#         pose_line_color = (0, 0, 255) # Default color for pose lines (Red for incorrect/neutral)

#         if results.pose_landmarks:
#             landmarks = results.pose_landmarks.landmark
#             h, w, _ = frame.shape

#             if exercise_mode == "squat":
#                 hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
#                        landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
#                 knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
#                         landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)
#                 ankle = (landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].y * h)
#                 shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)

#                 # Check visibility for squat landmarks
#                 if not all([landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold]):
#                     feedback = "Not all landmarks visible for squat tracking"
#                 else:
#                     knee_angle = calculate_angle(hip, knee, ankle)
#                     hip_angle = calculate_angle(shoulder, hip, knee)

#                     if knee_angle < 90 and position != "down":
#                         position = "down"
#                     elif knee_angle > 160 and position == "down":
#                         position = "up"
#                         squat_total += 1
#                         correct_posture = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
#                         if correct_posture:
#                             squat_correct += 1
#                         else:
#                             squat_incorrect += 1

#                     # Provide real-time feedback
#                     if knee_angle > 160:
#                         feedback += "Squat down more! "
#                     elif knee_angle < 80:
#                         feedback += "Stand up more! "
#                     if hip_angle < 80:
#                         feedback += "Keep back straight! "
#                     elif hip_angle > 160:
#                         feedback += "Lower your hips! "

#                     correct_posture_now = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
#                     pose_line_color = (0, 255, 0) if correct_posture_now else (0, 0, 255)

#                     # Display squat metrics and angles
#                     cv2.putText(frame, f'Squats Total: {squat_total}', (50, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Correct: {squat_correct}', (50, 80),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
#                     cv2.putText(frame, f'Incorrect: {squat_incorrect}', (50, 110),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                     cv2.putText(frame, f'Knee Angle: {int(knee_angle)}', (50, 140),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#             elif exercise_mode == "pushup":
#                 shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
#                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)
#                 elbow = (landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y * h)
#                 wrist = (landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x * w,
#                          landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y * h)
#                 hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
#                        landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
#                 knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
#                         landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)

#                 # Check visibility for push-up landmarks
#                 if not all([landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
#                             landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold]):
#                     feedback = "Not all landmarks visible for push-up tracking"
#                 else:
#                     elbow_angle = calculate_angle(shoulder, elbow, wrist)
#                     hip_angle = calculate_angle(shoulder, hip, knee)

#                     if elbow_angle < 90 and position != "down":
#                         position = "down"
#                     elif elbow_angle > 160 and position == "down":
#                         position = "up"
#                         pushup_total += 1
#                         correct_posture = (elbow_angle > 160) and (160 < hip_angle < 180)
#                         if correct_posture:
#                             pushup_correct += 1
#                         else:
#                             pushup_incorrect += 1

#                     # Real-time feedback for push-ups
#                     if elbow_angle > 160 and (160 < hip_angle < 180):
#                         feedback = "Good posture!"
#                         pose_line_color = (0, 255, 0) # Green for good posture
#                     else:
#                         feedback = "Adjust your posture"
#                         pose_line_color = (0, 0, 255) # Red for incorrect posture

#                     # Display push-up metrics and angles
#                     cv2.putText(frame, f'Push-ups Total: {pushup_total}', (50, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Correct: {pushup_correct}', (50, 80),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
#                     cv2.putText(frame, f'Incorrect: {pushup_incorrect}', (50, 110),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                     cv2.putText(frame, f'Elbow Angle: {int(elbow_angle)}', (50, 140),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#                     cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#             # Draw pose landmarks
#             mp_drawing.draw_landmarks(
#                 frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
#                 mp_drawing.DrawingSpec(color=pose_line_color, thickness=2, circle_radius=3),
#                 mp_drawing.DrawingSpec(color=pose_line_color, thickness=2, circle_radius=3)
#             )
#             # Display general feedback for pose
#             cv2.putText(frame, feedback, (50, 200),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, pose_line_color, 2)
#             # Display current exercise mode
#             cv2.putText(frame, f'Mode: {exercise_mode.capitalize()}', (50, 250),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
#         # Display face detection status (always shown)
#         cv2.putText(frame, face_status_text, (frame.shape[1] - 300, 50),
#                     cv2.FONT_HERSHEY_SIMPLEX, 1, face_color, 2)

#         if feedback and feedback != last_feedback:
#             last_feedback = feedback

#         ret, buffer = cv2.imencode('.jpg', frame)
#         if not ret:
#             continue
#         frame = buffer.tobytes()

#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
# # --- Flask Routes (API Endpoints) ---
def generate_frames():
    global output_frame, squat_total, squat_correct, squat_incorrect, \
           pushup_total, pushup_correct, pushup_incorrect, \
           position, last_feedback, streaming, exercise_mode, current_session_firebase_uid

    known_encodings = []
    if current_session_firebase_uid:
        known_encodings = load_known_encodings(current_session_firebase_uid)

    while streaming:
        with lock:
            if output_frame is None:
                continue
            frame = output_frame.copy()

        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        face_status_text = "No Face Detected"
        face_color = (255, 255, 255)
        face_boxes_to_draw = []

        small_frame_rgb = cv2.resize(frame_rgb, (0, 0), fx=0.25, fy=0.25)
        boxes = face_recognition.face_locations(small_frame_rgb)
        encs = face_recognition.face_encodings(small_frame_rgb, boxes)

        if boxes:
            face_detected_in_frame = False
            for (top, right, bottom, left), face_enc in zip(boxes, encs):
                t, r, b, l = [v * 4 for v in (top, right, bottom, left)]

                if current_session_firebase_uid and known_encodings:
                    matches = face_recognition.compare_faces(known_encodings, face_enc, tolerance=0.6)
                    if any(matches):
                        face_color = (0, 255, 0)
                        face_status_text = "Face Recognized"
                    else:
                        face_color = (0, 0, 255)
                        face_status_text = "Face Not Recognized"
                    face_detected_in_frame = True
                else:
                    face_color = (0, 0, 255)
                    face_status_text = "Face Detected (No UID)"
                    face_detected_in_frame = True

                face_boxes_to_draw.append(((l, t, r, b), face_status_text, face_color))

        results = pose.process(frame_rgb)
        frame = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

        feedback = ""
        pose_line_color = (0, 0, 255)

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            h, w, _ = frame.shape

            if exercise_mode == "squat":
                hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
                       landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
                knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
                        landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)
                ankle = (landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].x * w,
                         landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].y * h)
                shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
                            landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)

                if not all([landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold]):
                    feedback = "Not all landmarks visible for squat tracking"
                else:
                    knee_angle = calculate_angle(hip, knee, ankle)
                    hip_angle = calculate_angle(shoulder, hip, knee)

                    if knee_angle < 90 and position != "down":
                        position = "down"
                    elif knee_angle > 160 and position == "down":
                        position = "up"
                        squat_total += 1
                        correct_posture = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
                        if correct_posture:
                            squat_correct += 1
                        else:
                            squat_incorrect += 1

                    if knee_angle > 160:
                        feedback += "Squat down more! "
                    elif knee_angle < 80:
                        feedback += "Stand up more! "
                    if hip_angle < 80:
                        feedback += "Keep back straight! "
                    elif hip_angle > 160:
                        feedback += "Lower your hips! "

                    correct_posture_now = (90 <= knee_angle <= 160) and (80 <= hip_angle <= 160)
                    pose_line_color = (0, 255, 0) if correct_posture_now else (0, 0, 255)

                    cv2.putText(frame, f'Squats Total: {squat_total}', (50, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, f'Correct: {squat_correct}', (50, 80),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(frame, f'Incorrect: {squat_incorrect}', (50, 110),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                    cv2.putText(frame, f'Knee Angle: {int(knee_angle)}', (50, 140),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

            elif exercise_mode == "pushup":
                shoulder = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w,
                            landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)
                elbow = (landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x * w,
                         landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y * h)
                wrist = (landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x * w,
                         landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y * h)
                hip = (landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w,
                       landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)
                knee = (landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w,
                        landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)

                if not all([landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].visibility > threshold,
                            landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].visibility > threshold]):
                    feedback = "Not all landmarks visible for push-up tracking"
                else:
                    elbow_angle = calculate_angle(shoulder, elbow, wrist)
                    hip_angle = calculate_angle(shoulder, hip, knee)

                    if elbow_angle < 90 and position != "down":
                        position = "down"
                    elif elbow_angle > 160 and position == "down":
                        position = "up"
                        pushup_total += 1
                        correct_posture = (elbow_angle > 160) and (160 < hip_angle < 180)
                        if correct_posture:
                            pushup_correct += 1
                        else:
                            pushup_incorrect += 1

                    if elbow_angle > 160 and (160 < hip_angle < 180):
                        feedback = "Good posture!"
                        pose_line_color = (0, 255, 0)
                    else:
                        feedback = "Adjust your posture"
                        pose_line_color = (0, 0, 255)

                    cv2.putText(frame, f'Push-ups Total: {pushup_total}', (50, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, f'Correct: {pushup_correct}', (50, 80),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(frame, f'Incorrect: {pushup_incorrect}', (50, 110),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                    cv2.putText(frame, f'Elbow Angle: {int(elbow_angle)}', (50, 140),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, f'Hip Angle: {int(hip_angle)}', (50, 170),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

            mp_drawing.draw_landmarks(
                frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                mp_drawing.DrawingSpec(color=pose_line_color, thickness=2, circle_radius=3),
                mp_drawing.DrawingSpec(color=pose_line_color, thickness=2, circle_radius=3)
            )

            cv2.putText(frame, feedback, (50, 200),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, pose_line_color, 2)
            cv2.putText(frame, f'Mode: {exercise_mode.capitalize()}', (50, 250),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # Now draw face rectangles (after pose drawing)
        for (l, t, r, b), label, color in face_boxes_to_draw:
            cv2.rectangle(frame, (l, t), (r, b), color, 3)
            cv2.putText(frame, label, (l, t - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        if feedback and feedback != last_feedback:
            last_feedback = feedback

        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')


@exercise_bp.route("/start-stream", methods=["GET"])
def start_stream():
    global streaming, camera, initialized
    if not initialized or camera is None:
        camera = initialize_camera()
        if camera is None:
            return {"error": "Failed to initialize camera. Check connections and permissions."}, 500
    
    # Reload known encodings when stream starts to ensure it's up-to-date
    global known_encodings
    with session_uid_lock:
        if current_session_firebase_uid:
            known_encodings = load_known_encodings(current_session_firebase_uid)
        else:
            known_encodings = []
            print("Warning: No Firebase UID set for face recognition. Face detection will still work but not recognition.")

    streaming = True
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@exercise_bp.route("/stop-stream", methods=["GET"])
def stop_stream():
    global streaming, squat_total, squat_correct, squat_incorrect, \
           pushup_total, pushup_correct, pushup_incorrect
    streaming = False

    response = {"message": "Stream stopped successfully."}
    if exercise_mode == "squat":
        response["squat_counts"] = {
            "total": squat_total,
            "correct": squat_correct,
            "incorrect": squat_incorrect
        }
        squat_total = 0
        squat_correct = 0
        squat_incorrect = 0
    elif exercise_mode == "pushup":
        response["pushup_counts"] = {
            "total": pushup_total,
            "correct": pushup_correct,
            "incorrect": pushup_incorrect
        }
        pushup_total = 0
        pushup_correct = 0
        pushup_incorrect = 0
    return response, 200

@exercise_bp.route("/set-mode/<mode>", methods=["GET"])
def set_mode(mode):
    global exercise_mode, squat_total, squat_correct, squat_incorrect, \
           pushup_total, pushup_correct, pushup_incorrect, position

    if mode in ["squat", "pushup"]:
        exercise_mode = mode
        position = None
        if mode == "squat":
            pushup_total = 0
            pushup_correct = 0
            pushup_incorrect = 0
        else:
            squat_total = 0
            squat_correct = 0
            squat_incorrect = 0
        return {"message": f"Exercise mode set to '{mode}'."}, 200
    return {"error": "Invalid mode. Please use 'squat' or 'pushup'."}, 400

@exercise_bp.route("/set_session_uid", methods=["POST"])
def set_session_uid():
    global current_session_firebase_uid
    data = request.get_json()
    uid = data.get('firebaseUid')

    if not uid:
        return jsonify({"error": "firebaseUid is required"}), 400

    with session_uid_lock:
        current_session_firebase_uid = uid
    print(f"Backend global UID set to: {current_session_firebase_uid}")
    return jsonify({"message": f"Session UID set to {uid}"}), 200