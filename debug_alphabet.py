import cv2
import numpy as np
import mediapipe as mp
from tensorflow.keras.models import load_model
import sys

# --- CONFIGURATION ---
MODEL_PATH = 'alphabet_model.h5'
TARGET_SIGNS = np.array(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
# ---------------------

print("🧠 Loading Debugger...")
try:
    model = load_model(MODEL_PATH)
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    sys.exit()

mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils

def extract_keypoints(results):
    # POSE: Make relative and Normalize Scale
    if results.pose_landmarks:
        base_x = results.pose_landmarks.landmark[0].x
        base_y = results.pose_landmarks.landmark[0].y
        base_z = results.pose_landmarks.landmark[0].z
        pose = np.array([[res.x - base_x, res.y - base_y, res.z - base_z] for res in results.pose_landmarks.landmark]).flatten()
        max_val = np.max(np.abs(pose))
        if max_val > 0: pose = pose / max_val
    else:
        pose = np.zeros(33*3)
        
    # LEFT HAND: Make relative and Normalize Scale
    if results.left_hand_landmarks:
        base_x = results.left_hand_landmarks.landmark[0].x
        base_y = results.left_hand_landmarks.landmark[0].y
        base_z = results.left_hand_landmarks.landmark[0].z
        lh = np.array([[res.x - base_x, res.y - base_y, res.z - base_z] for res in results.left_hand_landmarks.landmark]).flatten()
        max_val = np.max(np.abs(lh))
        if max_val > 0: lh = lh / max_val
    else:
        lh = np.zeros(21*3)

    # RIGHT HAND: Make relative and Normalize Scale
    if results.right_hand_landmarks:
        base_x = results.right_hand_landmarks.landmark[0].x
        base_y = results.right_hand_landmarks.landmark[0].y
        base_z = results.right_hand_landmarks.landmark[0].z
        rh = np.array([[res.x - base_x, res.y - base_y, res.z - base_z] for res in results.right_hand_landmarks.landmark]).flatten()
        max_val = np.max(np.abs(rh))
        if max_val > 0: rh = rh / max_val
    else:
        rh = np.zeros(21*3)

    return np.concatenate([pose, lh, rh])

sequence = []
cap = cv2.VideoCapture(0)

print("🎥 Webcam Active. Look at the video feed for diagnostics.")

with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5, model_complexity=1) as holistic:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break

        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = holistic.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        
        mp_drawing.draw_landmarks(image, results.left_hand_landmarks, mp_holistic.HAND_CONNECTIONS)
        mp_drawing.draw_landmarks(image, results.right_hand_landmarks, mp_holistic.HAND_CONNECTIONS)

        keypoints = extract_keypoints(results)
        sequence.append(keypoints)
        sequence = sequence[-40:]
        
        # --- DIAGNOSTIC HUD ---
        # 1. Hand Detection Status
        lh_status = "YES" if results.left_hand_landmarks else "NO"
        rh_status = "YES" if results.right_hand_landmarks else "NO"
        cv2.putText(image, f"Left Hand Seen: {lh_status}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(image, f"Right Hand Seen: {rh_status}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # 2. Buffer Status
        buffer_color = (0, 255, 0) if len(sequence) == 40 else (0, 0, 255)
        cv2.putText(image, f"Frames in Buffer: {len(sequence)}/40", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, buffer_color, 2)

        # 3. Brain Scan (Top 3 Predictions)
        if len(sequence) == 40:
            input_data = np.expand_dims(sequence, axis=0)
            res = model.predict(input_data, verbose=0)[0]
            
            # Get the indices of the top 3 highest probabilities
            top_3_indices = np.argsort(res)[-3:][::-1]
            
            cv2.putText(image, "AI Top 3 Guesses:", (10, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            y_offset = 170
            for i in range(3):
                idx = top_3_indices[i]
                letter = TARGET_SIGNS[idx]
                conf = res[idx] * 100
                color = (0, 255, 0) if i == 0 else (200, 200, 200) # Highlight the #1 choice in green
                cv2.putText(image, f"{i+1}. {letter} ({conf:.1f}%)", (20, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                y_offset += 30

        cv2.imshow('ASL Debugger', image)

        # Press 'p' to print array shape to terminal
        key = cv2.waitKey(10) & 0xFF
        if key == ord('p'):
            print(f"\n--- DEBUG SNAPSHOT ---")
            print(f"Current Sequence Length: {len(sequence)}")
            if len(sequence) > 0:
                print(f"Shape of one frame: {sequence[-1].shape}")
                print(f"Number of Zeros in current frame: {np.count_nonzero(sequence[-1] == 0)} / 225")
        elif key == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()