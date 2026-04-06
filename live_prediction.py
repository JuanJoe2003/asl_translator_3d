import cv2
import numpy as np
import os
import mediapipe as mp
from tensorflow.keras.models import load_model

# --- CONFIGURATION ---
SEQUENCE_LENGTH = 40
THRESHOLD = 0.85  # AI must be 85% sure to speak
STABILITY_FRAMES = 8 # Must see same word 8 times to confirm
# ---------------------

# Load the brain
try:
    model = load_model('sign_language_model.h5')
    actions = np.load('sign_labels.npy')
    print("✅ Model loaded successfully.")
except:
    print("❌ Error: Could not load model. Run train_model.py first.")
    exit()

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

# Live Loop
cap = cv2.VideoCapture(0)
sequence = []
sentence = []
predictions = []
current_status = "Waiting..."

# Use complex model for better hand separation
with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5, model_complexity=2) as holistic:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break

        # 1. MIRRORING: UNCOMMENT THIS IF YOUR TRAINING DATA WAS MIRRORED
        # frame = cv2.flip(frame, 1)

        image, results = mediapipe_detection(frame, holistic)
        
        # --- FULL VISUALIZATION (Skeleton) ---
        mp_drawing.draw_landmarks(image, results.face_landmarks, mp_holistic.FACEMESH_TESSELATION, 
                                 None, mp_drawing_styles.get_default_face_mesh_tesselation_style())
        mp_drawing.draw_landmarks(image, results.pose_landmarks, mp_holistic.POSE_CONNECTIONS,
                                 landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style())
        mp_drawing.draw_landmarks(image, results.left_hand_landmarks, mp_holistic.HAND_CONNECTIONS)
        mp_drawing.draw_landmarks(image, results.right_hand_landmarks, mp_holistic.HAND_CONNECTIONS)

        # Logic
        hands_present = (results.left_hand_landmarks or results.right_hand_landmarks)
        keypoints = extract_keypoints(results)
        sequence.append(keypoints)
        sequence = sequence[-SEQUENCE_LENGTH:]

        # Default values for bar (so it doesn't crash if hands are missing)
        confidence = 0.0
        best_guess_id = 0

        if len(sequence) == SEQUENCE_LENGTH and hands_present:
            res = model.predict(np.expand_dims(sequence, axis=0), verbose=0)[0]
            best_guess_id = np.argmax(res)
            confidence = res[best_guess_id]
            current_word = actions[best_guess_id]
            
            predictions.append(best_guess_id)
            predictions = predictions[-STABILITY_FRAMES:]

            if confidence > THRESHOLD:
                unique_preds = np.unique(predictions)
                if len(unique_preds) == 1 and unique_preds[0] == best_guess_id:
                    current_status = f"Translated: {current_word.upper()}"
                    
                    if len(sentence) > 0:
                        if current_word != sentence[-1]:
                            sentence.append(current_word)
                    else:
                        sentence.append(current_word)
                else:
                     current_status = "Stabilizing..."
            else:
                current_status = "..." 
        elif not hands_present:
             current_status = "Waiting for hands..."

        # Limit sentence history
        if len(sentence) > 5: 
            sentence = sentence[-5:]

        # --- THE ACCURACY BAR (UI) ---
        # 1. Background Bar (Dark Blue)
        cv2.rectangle(image, (0, 450), (640, 480), (245, 117, 16), -1) 
        
        # 2. Fill Bar based on confidence
        if hands_present:
            bar_width = int(confidence * 640)
            # Green if confident, Red if guessing
            color = (0, 255, 0) if confidence > THRESHOLD else (0, 0, 255) 
            cv2.rectangle(image, (0, 450), (bar_width, 480), color, -1)
            
            # 3. Text Overlay
            display_conf = int(confidence * 100)
            display_word = actions[best_guess_id] if len(actions) > 0 else ""
            cv2.putText(image, f"Conf: {display_conf}% - {display_word}", (10, 470), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        else:
             cv2.putText(image, "NO HANDS DETECTED", (10, 470), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)

        # Top Status Bar
        cv2.rectangle(image, (0, 0), (640, 40), (245, 117, 16), -1)
        cv2.putText(image, current_status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        
        cv2.imshow('ASL Translator Pro', image)

        if cv2.waitKey(10) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()