# gesture_detector.py
import mediapipe as mp
import cv2

class GestureDetector:
    def __init__(self):
        # MediaPipe 핸드 트래킹 초기화
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1, 
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )

    def detect_status(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.hands.process(rgb)
        
        if not result.multi_hand_landmarks:
            return "WAITING"

        for hand_landmarks in result.multi_hand_landmarks:
            lm = hand_landmarks.landmark
            # 손가락 끝(Tip)과 관절(Pip)의 y좌표 비교로 접힘 판단
            fingers = [1 if lm[t].y < lm[p].y else 0 for t, p in [(8,6), (12,10), (16,14), (20,18)]]
            total = sum(fingers)
            
            if total >= 4: return "READY" # 손바닥 펴기
            if total == 0: return "FIST"  # 주먹 쥐기
            
        return "CHECK"