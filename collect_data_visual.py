import cv2
import numpy as np
import os
import mediapipe as mp

# --- CONFIGURATION ---
DATA_PATH = os.path.join('MP_Data') 
sequence_length = 40    # Frames per video
# ---------------------

mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

def mediapipe_detection(image, model):
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image.flags.writeable = False
    results = model.process(image)
    image.flags.writeable = True
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    return image, results

def extract_keypoints(results):
    pose = np.array([[res.x, res.y, res.z] for res in results.pose_landmarks.landmark]).flatten() if results.pose_landmarks else np.zeros(33*3)
    lh = np.array([[res.x, res.y, res.z] for res in results.left_hand_landmarks.landmark]).flatten() if results.left_hand_landmarks else np.zeros(21*3)
    rh = np.array([[res.x, res.y, res.z] for res in results.right_hand_landmarks.landmark]).flatten() if results.right_hand_landmarks else np.zeros(21*3)
    return np.concatenate([pose, lh, rh])

# --- UPDATED INPUT SECTION ---
# 1. Input the Action Name
action_name = input("Enter the name of the action to collect (e.g., 'cool'): ").lower()

# 2. Input the Number of Videos
try:
    no_sequences = int(input("How many clips do you want to record? (e.g., 30): "))
except ValueError:
    print("Invalid number entered. Defaulting to 30.")
    no_sequences = 30
# -----------------------------

# Create folder if it doesn't exist
action_path = os.path.join(DATA_PATH, action_name)
try: 
    os.makedirs(action_path)
except:
    pass

# Check if data already exists to avoid overwriting
# We find the highest existing folder number (e.g. if '29' exists, we start at '30')
existing_files = [int(f) for f in os.listdir(action_path) if f.isdigit()] # Check for folder names that are numbers
start_sequence = 0
if len(existing_files) > 0:
    start_sequence = max(existing_files) + 1
    print(f"⚠️ Data already exists. Adding new clips starting from #{start_sequence}")

cap = cv2.VideoCapture(0)

# Set complexity to 2 to match your Live Script!
with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5, model_complexity=2) as holistic:
    
    # Loop through sequences (Updated to use start_sequence)
    for sequence in range(start_sequence, start_sequence + no_sequences):
        # Loop through video length
        for frame_num in range(sequence_length):

            ret, frame = cap.read()
            if not ret: break

            # MIRROR FIX: Match this to your live_prediction.py!
            # frame = cv2.flip(frame, 1)

            image, results = mediapipe_detection(frame, holistic)

            # --- VISUAL FEEDBACK (So you stay in frame) ---
            mp_drawing.draw_landmarks(image, results.pose_landmarks, mp_holistic.POSE_CONNECTIONS,
                                     landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style())
            mp_drawing.draw_landmarks(image, results.left_hand_landmarks, mp_holistic.HAND_CONNECTIONS)
            mp_drawing.draw_landmarks(image, results.right_hand_landmarks, mp_holistic.HAND_CONNECTIONS)

            # Wait logic
            if frame_num == 0:
                cv2.putText(image, 'STARTING COLLECTION', (120,200), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255, 0), 4, cv2.LINE_AA)
                cv2.putText(image, f'Collecting "{action_name}" Video #{sequence}', (15,12), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
                cv2.imshow('OpenCV Feed', image)
                cv2.waitKey(2000) # 2 second pause between videos
            else: 
                cv2.putText(image, f'Collecting "{action_name}" Video #{sequence}', (15,12), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
                cv2.imshow('OpenCV Feed', image)

            # Export keypoints
            keypoints = extract_keypoints(results)
            
            npy_path = os.path.join(action_path, str(sequence)) # saves as '0.npy'
            np.save(npy_path, keypoints)

            if cv2.waitKey(10) & 0xFF == ord('q'):
                break
                
    cap.release()
    cv2.destroyAllWindows()