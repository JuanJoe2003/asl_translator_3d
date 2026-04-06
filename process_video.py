# process_video.py - Corrected for MediaPipe Updates

import cv2
import mediapipe as mp
import json
import os

# --- Configuration ---
SOURCE_FOLDER_PATH = "source_videos"
OUTPUT_JSON_FOLDER = "frontend/models"
OUTPUT_VIDEO_FOLDER = "debug_videos" 

def landmarks_to_dict(landmark_list):
    """Helper function to convert a MediaPipe landmark list to a list of dictionaries."""
    if landmark_list is None:
        return []
    return [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in landmark_list.landmark]

def process_single_video(video_path, json_output_path, video_output_path):
    """Processes a single video file using MediaPipe Holistic."""
    mp_holistic = mp.solutions.holistic
    mp_drawing = mp.solutions.drawing_utils
    holistic = mp_holistic.Holistic(
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video file {video_path}")
        return

    # Video Writer Setup
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS)) if cap.get(cv2.CAP_PROP_FPS) > 0 else 30
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(video_output_path, fourcc, fps, (frame_width, frame_height))

    all_frames_data = []
    
    while cap.isOpened():
        success, image = cap.read()
        if not success:
            break

        # Process the image with Holistic
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = holistic.process(rgb_image)
        
        # --- CORRECTED DATA EXTRACTION ---
        # Instead of 'multi_hand_landmarks', we now access left and right hands directly.
        frame_data = {
            "pose": landmarks_to_dict(results.pose_landmarks),
            "face": landmarks_to_dict(results.face_landmarks),
            "left_hand": landmarks_to_dict(results.left_hand_landmarks),
            "right_hand": landmarks_to_dict(results.right_hand_landmarks)
        }
        all_frames_data.append(frame_data)
        
        # --- Draw the full Holistic skeleton on the debug video ---
        mp_drawing.draw_landmarks(image, results.face_landmarks, mp_holistic.FACEMESH_CONTOURS, mp_drawing.DrawingSpec(color=(80,110,10), thickness=1), mp_drawing.DrawingSpec(color=(80,256,121), thickness=1))
        mp_drawing.draw_landmarks(image, results.pose_landmarks, mp_holistic.POSE_CONNECTIONS, mp_drawing.DrawingSpec(color=(80,22,10), thickness=2), mp_drawing.DrawingSpec(color=(80,44,121), thickness=2))
        mp_drawing.draw_landmarks(image, results.left_hand_landmarks, mp_holistic.HAND_CONNECTIONS, mp_drawing.DrawingSpec(color=(121,22,76), thickness=2), mp_drawing.DrawingSpec(color=(121,44,250), thickness=2))
        mp_drawing.draw_landmarks(image, results.right_hand_landmarks, mp_holistic.HAND_CONNECTIONS, mp_drawing.DrawingSpec(color=(245,117,66), thickness=2), mp_drawing.DrawingSpec(color=(245,66,230), thickness=2))
        
        out.write(image)

    # Release all resources
    cap.release()
    out.release()
    holistic.close()

    # Save the JSON data
    with open(json_output_path, "w") as f:
        json.dump(all_frames_data, f, indent=2) 
    
    print(f"-> Saved JSON data to {json_output_path}")
    print(f"-> Saved debug video to {video_output_path}")

def batch_process_videos():
    """Finds and processes all videos in the source folder, skipping duplicates."""
    os.makedirs(OUTPUT_JSON_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_VIDEO_FOLDER, exist_ok=True)
    
    try:
        video_files = os.listdir(SOURCE_FOLDER_PATH)
    except FileNotFoundError:
        print(f"ERROR: The folder '{SOURCE_FOLDER_PATH}' was not found.")
        return

    print(f"Found {len(video_files)} files. Starting batch processing...")

    for video_file in video_files:
        if not video_file.lower().endswith(('.mp4', '.mov', '.avi')):
            continue

        base_name = os.path.splitext(video_file)[0]
        json_output_path = os.path.join(OUTPUT_JSON_FOLDER, f"{base_name}.json")
        
        if os.path.exists(json_output_path):
            print(f"Skipping '{video_file}' -> JSON file already exists.")
            continue
        
        input_path = os.path.join(SOURCE_FOLDER_PATH, video_file)
        video_output_path = os.path.join(OUTPUT_VIDEO_FOLDER, f"{base_name}_debug.mp4")
        
        print(f"\nProcessing '{video_file}'...")
        process_single_video(input_path, json_output_path, video_output_path)
    
    print("\nBatch processing complete!")

if __name__ == '__main__':
    batch_process_videos()