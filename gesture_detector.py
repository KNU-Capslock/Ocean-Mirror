# gesture_detector.py
import mediapipe as mp
import cv2
import numpy as np

class GestureDetector:
    def __init__(self):
        # MediaPipe 초기화
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1, 
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5
        )

    def _calc_angle(self, p1, p2, p3):
        v1 = np.array([p1.x - p2.x, p1.y - p2.y, p1.z - p2.z])
        v2 = np.array([p3.x - p2.x, p3.y - p2.y, p3.z - p2.z])
        
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0: return 0
        
        cos_angle = np.dot(v1, v2) / (norm1 * norm2)
        cos_angle = np.clip(cos_angle, -1.0, 1.0)
        return np.degrees(np.arccos(cos_angle))

    def detect_status(self, frame):

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.hands.process(rgb)
        
        if not result.multi_hand_landmarks:
            return "WAITING"

        for hand_landmarks in result.multi_hand_landmarks:
            lm = hand_landmarks.landmark
            fingers_open = []
            
            # 엄지는 기존 로직 유지 (각도 160 미만 & 거리 확보)
            thumb_angle = self._calc_angle(lm[2], lm[3], lm[4])
            dist_thumb_pinky = np.hypot(lm[4].x - lm[17].x, lm[4].y - lm[17].y)

            is_thumb_open = thumb_angle < 160 and dist_thumb_pinky > 0.1
            fingers_open.append(1 if is_thumb_open else 0)

            finger_indices = [
                (5, 6, 8),   
                (9, 10, 12), 
                (13, 14, 16),
                (17, 18, 20) 
            ]
            
            for mcp, pip, tip in finger_indices:
                angle = self._calc_angle(lm[mcp], lm[pip], lm[tip])
                
                # [수정 1] 각도 기준 완화 (150 -> 140)
                if angle > 140: 
                    fingers_open.append(1)
                else:
                    fingers_open.append(0)

            total_open = sum(fingers_open)
            
            if total_open >= 4: 
                return "READY"

            elif total_open <= 0: 
                return "FIST"
            
            else:
                return "CHECK"
            
        return "CHECK"