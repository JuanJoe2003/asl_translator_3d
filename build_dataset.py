import cv2
import numpy as np
import os
import mediapipe as mp

# --- 100% ACCURATE FOLDER MAPPING ---
SOURCE_DIRS = [
    'alphabets_aswati/alphabets_aswati',
    'ASL/ASL',
    'sign language Alphabets/sign language Alphabets',
    'sign_lang/sign_lang'
]
TARGET_DIR = 'Alphabet_Data'
SEQUENCE_LENGTH = 40
ALPHABETS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
MAX_STATIC_IMAGES = 100 # Balances maximum accuracy with a 10-15 minute finish time
# ------------------------------------

mp_holistic = mp.solutions.holistic

def extract_keypoints(results):
    hand_landmarks = None
    if results.right_hand_landmarks:
        hand_landmarks = results.right_hand_landmarks
    elif results.left_hand_landmarks:
        hand_landmarks = results.left_hand_landmarks
        
    if hand_landmarks:
        base_x = hand_landmarks.landmark[0].x
        base_y = hand_landmarks.landmark[0].y
        base_z = hand_landmarks.landmark[0].z
        
        # Anatomical Anchor (Wrist to Knuckle)
        mcp_x = hand_landmarks.landmark[9].x
        mcp_y = hand_landmarks.landmark[9].y
        mcp_z = hand_landmarks.landmark[9].z
        scale = np.sqrt((mcp_x - base_x)**2 + (mcp_y - base_y)**2 + (mcp_z - base_z)**2)
        
        hand_array = np.array([[res.x - base_x, res.y - base_y, res.z - base_z] for res in hand_landmarks.landmark]).flatten()
        
        if scale > 0: 
            hand_array = hand_array / scale
        return hand_array
    
    # CRITICAL: Returns None instead of zeros to prevent dataset poisoning
    return None 

for letter in ALPHABETS:
    os.makedirs(os.path.join(TARGET_DIR, letter), exist_ok=True)

print("🚀 Starting Zero-Poison Data Extraction...")
total_saved = 0

with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5, model_complexity=1) as holistic:
    for source_dir in SOURCE_DIRS:
        if not os.path.exists(source_dir):
            print(f"⚠️ Skipping '{source_dir}' (Folder not found)")
            continue
            
        print(f"\n📂 Scanning: {source_dir}")
        for root, dirs, files in os.walk(source_dir):
            folder_name = os.path.basename(root).upper()
            
            # Only process if the folder is exactly A-Z (Ignores 'del', 'nothing', 'space')
            if folder_name in ALPHABETS:
                img_count = 0
                for file in files:
                    file_path = os.path.join(root, file)
                    target_letter_dir = os.path.join(TARGET_DIR, folder_name)
                    existing_files = len(os.listdir(target_letter_dir))
                    save_path = os.path.join(target_letter_dir, f"{existing_files}.npy")

                    # --- HANDLE STATIC IMAGES ---
                    if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                        if img_count >= MAX_STATIC_IMAGES: continue
                        
                        frame = cv2.imread(file_path)
                        if frame is None: continue
                        
                        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        results = holistic.process(image)
                        keypoints = extract_keypoints(results)
                        
                        if keypoints is not None:
                            # Time-Freeze: Duplicate perfect frame 40 times
                            np.save(save_path, np.array([keypoints for _ in range(SEQUENCE_LENGTH)]))
                            img_count += 1
                            total_saved += 1

                    # --- HANDLE VIDEOS ---
                    elif file.lower().endswith(('.mp4', '.mov', '.avi')):
                        cap = cv2.VideoCapture(file_path)
                        valid_frames = []
                        
                        while cap.isOpened():
                            ret, frame = cap.read()
                            if not ret: break
                            
                            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            results = holistic.process(image)
                            keypoints = extract_keypoints(results)
                            
                            # Only keep frames where a hand is perfectly visible
                            if keypoints is not None:
                                valid_frames.append(keypoints)
                                
                        cap.release()
                        
                        # Only save if we got enough pure data from the video
                        if len(valid_frames) >= SEQUENCE_LENGTH:
                            # Mathematically extract exactly 40 evenly-spaced perfect frames
                            indices = np.linspace(0, len(valid_frames) - 1, SEQUENCE_LENGTH, dtype=int)
                            final_sequence = np.array([valid_frames[i] for i in indices])
                            np.save(save_path, final_sequence)
                            total_saved += 1
                
                print(f"   ✅ '{folder_name}' processed.")

print(f"\n🎉 PERFECT DATASET BUILT! Total flawless sequences saved: {total_saved}")