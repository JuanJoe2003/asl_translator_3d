import cv2
import numpy as np
import os
import mediapipe as mp

# --- CONFIGURATION ---
# Where you put the videos your friends sent you
SOURCE_ROOT = 'raw_friends_data' 
# Where the "brain data" goes
DEST_FOLDER = os.path.join('frontend', 'models')
SEQUENCE_LENGTH = 40
# ---------------------

mp_holistic = mp.solutions.holistic

def extract_keypoints(results):
    # Pose (33*3)
    if results.pose_landmarks:
        pose = np.array([[res.x, res.y, res.z] for res in results.pose_landmarks.landmark]).flatten()
    else:
        pose = np.zeros(33*3)
        
    # Left Hand (21*3)
    if results.left_hand_landmarks:
        lh = np.array([[res.x, res.y, res.z] for res in results.left_hand_landmarks.landmark]).flatten()
    else:
        lh = np.zeros(21*3)
        
    # Right Hand (21*3)
    if results.right_hand_landmarks:
        rh = np.array([[res.x, res.y, res.z] for res in results.right_hand_landmarks.landmark]).flatten()
    else:
        rh = np.zeros(21*3)
        
    return np.concatenate([pose, lh, rh])

def process_all_folders():
    if not os.path.exists(DEST_FOLDER):
        os.makedirs(DEST_FOLDER)
        
    # Get all subfolders (each folder should be a word, e.g., 'basketball')
    if not os.path.exists(SOURCE_ROOT):
        print(f"❌ Error: Create the folder '{SOURCE_ROOT}' and put your friends' video folders inside it!")
        return

    word_folders = [f for f in os.listdir(SOURCE_ROOT) if os.path.isdir(os.path.join(SOURCE_ROOT, f))]
    
    print(f"📂 Found {len(word_folders)} word folders: {word_folders}")
    
    with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
        
        for word in word_folders:
            word_path = os.path.join(SOURCE_ROOT, word)
            videos = [f for f in os.listdir(word_path) if f.lower().endswith(('.mp4', '.mov', '.avi'))]
            
            print(f"   Processing '{word}': {len(videos)} videos found...")
            
            count = 0
            for vid_name in videos:
                vid_path = os.path.join(word_path, vid_name)
                
                # Create a unique name for the brain file
                # e.g., basketball_friend_001.npy
                save_name = f"{word}_friend_{count}.npy"
                save_path = os.path.join(DEST_FOLDER, save_name)
                
                if os.path.exists(save_path):
                    count += 1
                    continue

                cap = cv2.VideoCapture(vid_path)
                frames = []
                
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret: break
                    
                    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = holistic.process(image)
                    keypoints = extract_keypoints(results)
                    frames.append(keypoints)

                cap.release()
                
                # Normalize Length (Sequence 40)
                if len(frames) == 0:
                    continue
                    
                frames = np.array(frames)
                if len(frames) >= SEQUENCE_LENGTH:
                    start = (len(frames) - SEQUENCE_LENGTH) // 2
                    window = frames[start : start + SEQUENCE_LENGTH]
                else:
                    window = np.zeros((SEQUENCE_LENGTH, 225))
                    window[:len(frames)] = frames

                np.save(save_path, window)
                count += 1
            
            print(f"   ✅ Saved {count} samples for '{word}'")

    print("\n🎉 All friends' data processed!")

if __name__ == '__main__':
    process_all_folders()