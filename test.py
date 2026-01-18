import cv2
import mediapipe as mp
import time
import requests
import os
import sys
import numpy as np

# --- 설정 구간 ---
BACKEND_URL = "http://localhost:8080/api/images/upload" 
USER_ID = "test_user"

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)

print("📸 [System] 카메라 연결 시도 (세로 모드 준비)...")

gst_pipeline = (
    "libcamerasrc ! "
    "video/x-raw, width=640, height=480, format=NV12 ! " 
    "videoconvert ! "
    "video/x-raw, format=(string)BGR ! "
    "appsink drop=1"
)

cap = cv2.VideoCapture(gst_pipeline, cv2.CAP_GSTREAMER)

if not cap.isOpened():
    print("❌ [Error] 카메라 열기 실패!")
    sys.exit(1)

print("✅ [System] 연결 성공! 카메라를 세로로 세워주세요.")

if not os.path.exists('captures'):
    os.makedirs('captures')

# 색감 자동 보정 함수
def correct_white_balance(image):
    result = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    avg_a = np.average(result[:, :, 1])
    avg_b = np.average(result[:, :, 2])
    result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result = cv2.cvtColor(result, cv2.COLOR_LAB2BGR)
    return result

def upload_photo(filepath):
    print(f"📡 (가상) 사진 업로드 완료: {filepath}")

# 변수 초기화
is_ready = False       
fist_start_time = 0    
capture_delay = 1.0    
last_capture_time = 0  
last_status = ""

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.1)
            continue

        # 1. 색감 보정
        frame = correct_white_balance(frame)

        # 2. ★ [핵심] 영상을 90도 회전 (카메라 설치 방향에 따라 조절하세요)
        # cv2.ROTATE_90_CLOCKWISE : 시계방향 90도 (오른쪽으로 눕혔을 때)
        # cv2.ROTATE_90_COUNTERCLOCKWISE : 반시계방향 90도 (왼쪽으로 눕혔을 때)
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)

        # 3. 거울 모드 (회전 후 좌우 반전)
        # 1: 좌우 반전, 0: 상하 반전. 
        # 회전 방향에 따라 상하/좌우가 헷갈릴 수 있으니 화면 보면서 0 또는 1로 바꾸세요.
        frame = cv2.flip(frame, 1)

        # 4. 이제 MediaPipe에 들어가는 이미지는 '세로(480x640)'가 됩니다.
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb_frame)
        
        current_status = "Waiting..."
        
        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:
                lm = hand_landmarks.landmark
                fingers_open = []
                for tip, pip in [(8,6), (12,10), (16,14), (20,18)]:
                    if lm[tip].y < lm[pip].y: fingers_open.append(1)
                    else: fingers_open.append(0)
                
                total_open = sum(fingers_open)

                if total_open >= 4:
                    is_ready = True
                    fist_start_time = 0
                    current_status = "✋ READY"
                    
                elif total_open == 0:
                    if is_ready:
                        if fist_start_time == 0: 
                            fist_start_time = time.time()
                            print("✊ 카운트다운...")
                        
                        elapsed = time.time() - fist_start_time
                        
                        if elapsed >= capture_delay:
                            cur_time = time.time()
                            if cur_time - last_capture_time > 2.0:
                                filename = f"captures/ootd_{int(cur_time)}.jpg"
                                cv2.imwrite(filename, frame)
                                print(f"\n📸 [세로모드] 촬영됨: {filename}")
                                upload_photo(filename)
                                
                                is_ready = False
                                fist_start_time = 0
                                last_capture_time = cur_time
                                current_status = "CAPTURED!"
                        else:
                            current_status = f"✊ {int(elapsed*100)}%"
                    else:
                        current_status = "⚠️ Open First"
                else:
                    fist_start_time = 0
                    current_status = "✋/✊ Check"

        if current_status != last_status:
            print(f"STATUS: {current_status}")
            last_status = current_status

except KeyboardInterrupt:
    print("\n👋 종료")

finally:
    cap.release()