from flask import Flask, request, jsonify
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import base64
import math

app = Flask(__name__)
CORS(app) # Allow frontend to communicate with backend

print("🧠 Initializing 2D Geometric Vision Engine...")
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=True, # We are processing single frames from the API
    max_num_hands=1,
    min_detection_confidence=0.5
)
print("✅ Engine Ready!")

# --- THE PURE 2D MATH ENGINE ---
def get_2d_dist(p1, p2, lm):
    # Calculates distance using ONLY X and Y pixels to avoid Z-axis occlusion bugs
    return math.hypot(lm[p1].x - lm[p2].x, lm[p1].y - lm[p2].y)

def detect_letter_geometry(hand_landmarks):
    lm = hand_landmarks.landmark
    
    palm_size = get_2d_dist(0, 9, lm)
    if palm_size == 0: return "?"

    # Check if fingers are extended (Y-axis)
    index_up = lm[8].y < lm[6].y
    middle_up = lm[12].y < lm[10].y
    ring_up = lm[16].y < lm[14].y
    pinky_up = lm[20].y < lm[18].y
    
    fingers_up = [index_up, middle_up, ring_up, pinky_up]
    thumb_out = get_2d_dist(4, 17, lm) > (palm_size * 0.8)
    
    # 4 Fingers
    if fingers_up == [True, True, True, True]: return "B"
    # 3 Fingers
    if fingers_up == [True, True, True, False]: return "W"
    if fingers_up == [False, True, True, True] and get_2d_dist(4,8,lm)/palm_size < 0.4: return "F" 
    # 2 Fingers
    if fingers_up == [True, True, False, False]:
        return "V" if (get_2d_dist(8, 12, lm) / palm_size) > 0.3 else "U"
    # 1 Finger
    if fingers_up == [True, False, False, False]:
        return "L" if thumb_out else "D"
    if fingers_up == [False, False, False, True]:
        return "Y" if thumb_out else "I"
        
    # 0 Fingers (Fists and Curves)
    if fingers_up == [False, False, False, False]:
        if lm[8].y < lm[5].y + (palm_size * 0.2):
            if get_2d_dist(4, 8, lm) / palm_size < 0.4: return "O"
            else: return "C"
        else:
            dist_thumb_to_index = get_2d_dist(4, 5, lm) / palm_size
            dist_thumb_to_pinky = get_2d_dist(4, 17, lm) / palm_size
            
            if dist_thumb_to_pinky < 0.5: return "M"
            elif get_2d_dist(8, 0, lm) / palm_size < 0.4: return "E"
            elif dist_thumb_to_index < 0.4: return "A"
            else: return "S"
            
    return "?"

# --- API ROUTES ---

@app.route('/api/detect', methods=['POST'])
def detect_sign():
    try:
        data = request.json
        image_base64 = data.get('image')
        
        if not image_base64:
            return jsonify({'predicted': '?', 'confidence': 0.0}), 400

        # Decode the base64 image from the frontend
        img_bytes = base64.b64decode(image_base64)
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        
        # Convert BGR to RGB for MediaPipe
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(image_rgb)
        
        if results.multi_hand_landmarks:
            # We found a hand! Run the geometry math.
            hand_landmarks = results.multi_hand_landmarks[0]
            prediction = detect_letter_geometry(hand_landmarks)
            
            # If the math finds a valid letter, return 100% confidence. Otherwise, 0%.
            confidence = 1.0 if prediction != "?" else 0.0
            return jsonify({'predicted': prediction, 'confidence': confidence})
            
        else:
            # No hand detected in the frame
            return jsonify({'predicted': '?', 'confidence': 0.0})

    except Exception as e:
        print(f"Error processing frame: {e}")
        return jsonify({'predicted': '?', 'confidence': 0.0}), 500

# Mock progress route so your frontend doesn't throw a 404 error
@app.route('/api/progress', methods=['POST'])
def mock_progress():
    return jsonify({"success": True, "message": "Progress recorded"})

if __name__ == '__main__':
    # Run the Flask server on port 5000
    app.run(debug=True, port=5000)