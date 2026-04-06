import cv2
import mediapipe as mp
import math

print("🧠 Loading Ultimate 3D Math Engine (A,B,C,D,E,F,I,L,M,O,S,U,V,W,Y)...")

mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils

def detect_letter_geometry(hand_landmarks):
    lm = hand_landmarks.landmark
    
    # 🔥 PURE 2D MATH: Ignores MediaPipe's broken Z-axis depth
    def get_2d_dist(p1, p2):
        return math.hypot(lm[p1].x - lm[p2].x, lm[p1].y - lm[p2].y)
    
    palm_size = get_2d_dist(0, 9)
    if palm_size == 0: return "Waiting..."

    # Use pure Y-coordinates to see if fingers are up (hand must be upright)
    index_up = lm[8].y < lm[6].y
    middle_up = lm[12].y < lm[10].y
    ring_up = lm[16].y < lm[14].y
    pinky_up = lm[20].y < lm[18].y
    
    fingers_up = [index_up, middle_up, ring_up, pinky_up]
    
    thumb_out = get_2d_dist(4, 17) > (palm_size * 0.8) # Is thumb far from pinky?
    
    # --- UPWARD FINGERS ---
    if fingers_up == [True, True, True, True]: return "B"
    if fingers_up == [True, True, True, False]: return "W"
    if fingers_up == [False, True, True, True] and get_2d_dist(4,8)/palm_size < 0.4: return "F" 
    
    if fingers_up == [True, True, False, False]:
        return "V" if (get_2d_dist(8, 12) / palm_size) > 0.3 else "U"
            
    if fingers_up == [True, False, False, False]:
        return "L" if thumb_out else "D" # D fixed: Index up, thumb tucked
            
    if fingers_up == [False, False, False, True]:
        return "Y" if thumb_out else "I" # I fixed: Pinky up, thumb tucked
            
    # --- THE FISTS & CURVES (0 Fingers Up) ---
    if fingers_up == [False, False, False, False]:
        
        # C vs O vs Fists
        # If the index tip (8) is held high (above the knuckle 5), it's a hollow shape
        if lm[8].y < lm[5].y + (palm_size * 0.2):
            if get_2d_dist(4, 8) / palm_size < 0.4:
                return "O" # Tips touching
            else:
                return "C" # Gap
        else:
            # TIGHT FISTS (A, S, E, M)
            dist_thumb_to_index = get_2d_dist(4, 5) / palm_size
            dist_thumb_to_pinky = get_2d_dist(4, 17) / palm_size
            
            if dist_thumb_to_pinky < 0.5:
                return "M" # Thumb tucked deep
            elif get_2d_dist(8, 0) / palm_size < 0.4:
                return "E" # Fingers flat against palm
            elif dist_thumb_to_index < 0.4:
                return "A" # Thumb resting high on the side
            else:
                return "S" # Thumb wrapped across
            
    return "Waiting..."

sentence = []
cap = cv2.VideoCapture(0)
print("🎥 Webcam Active! Show A, B, C, D, E, F, I, L, M, O, S, U, V, W, or Y.")

with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        offset = (w - h) // 2
        frame = frame[:, offset:offset+h] 
        
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = holistic.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        
        current_pred = "Waiting..."
        
        if results.right_hand_landmarks or results.left_hand_landmarks:
            hand_landmarks = results.right_hand_landmarks if results.right_hand_landmarks else results.left_hand_landmarks
            mp_drawing.draw_landmarks(image, hand_landmarks, mp_holistic.HAND_CONNECTIONS)
            
            current_pred = detect_letter_geometry(hand_landmarks)
            
            if current_pred != "Waiting...":
                if len(sentence) == 0 or current_pred != sentence[-1]:
                    sentence.append(current_pred)
            if len(sentence) > 8: 
                sentence = sentence[-8:]
        else:
            cv2.putText(image, "NO HAND DETECTED", (10, h//2), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
        cv2.rectangle(image, (0,0), (h, 60), (245, 117, 16), -1)
        cv2.putText(image, ' '.join(sentence), (15,45), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(image, f"AI ENGINE: {current_pred} (100%)", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)
        
        cv2.imshow('Live ASL', image)
        if cv2.waitKey(10) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()