import cv2
import numpy as np
import os
import mediapipe as mp

# --- CONFIGURATION ---
SOURCE_FOLDER = os.path.join('source_videos', 'asl_citizen')
DEST_FOLDER = os.path.join('frontend', 'models')
SEQUENCE_LENGTH = 40  # Must match your training settings
# ---------------------

mp_holistic = mp.solutions.holistic

def extract_keypoints(results):
    # Flatten landmarks into a single array (Pose + LH + RH)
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

def process_videos():
    if not os.path.exists(DEST_FOLDER):
        os.makedirs(DEST_FOLDER)
        
    video_files = [f for f in os.listdir(SOURCE_FOLDER) if f.endswith('.mp4')]
    print(f"📂 Found {len(video_files)} videos in {SOURCE_FOLDER}")
    print("⏳ Processing... This may take a few minutes.")
    
    count = 0
    with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
        for video_name in video_files:
            video_path = os.path.join(SOURCE_FOLDER, video_name)
            save_name = video_name.replace('.mp4', '.npy')
            save_path = os.path.join(DEST_FOLDER, save_name)
            
            # Skip if already processed
            if os.path.exists(save_path):
                continue

            cap = cv2.VideoCapture(video_path)
            frames = []
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # MediaPipe Processing
                image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image.flags.writeable = False
                results = holistic.process(image)
                
                keypoints = extract_keypoints(results)
                frames.append(keypoints)

            cap.release()
            
            # Normalize Length (Pad or Truncate to 40 frames)
            if len(frames) == 0:
                print(f"⚠️ Empty/Corrupt video: {video_name}")
                continue
                
            frames = np.array(frames)
            
            # If video is too long, take the middle section
            if len(frames) >= SEQUENCE_LENGTH:
                start = (len(frames) - SEQUENCE_LENGTH) // 2
                window = frames[start : start + SEQUENCE_LENGTH]
            # If video is too short, pad with zeros
            else:
                window = np.zeros((SEQUENCE_LENGTH, 225))
                window[:len(frames)] = frames

            np.save(save_path, window)
            count += 1
            if count % 10 == 0:
                print(f"Processed {count} videos...")

    print(f"✅ Success! Converted {count} new videos to brain data.")

if __name__ == '__main__':
    process_videos()