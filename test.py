import cv2
import mediapipe as mp
import time
import requests
import os
import sys
import numpy as np
import json

# --- 설정 구간 ---
BACKEND_URL = "https://o-cean-api.duckdns.org/posts"
TOKEN_FILE = "device_token.json"  # QR 스캔으로 생성된 토큰 파일

# 1. 저장된 토큰을 읽어오는 함수 추가
def load_token():
    if not os.path.exists(TOKEN_FILE):
        print(f"❌ [Error] {TOKEN_FILE} 파일이 없습니다. 먼저 QR 로그인을 진행하세요.")
        return None
    try:
        with open(TOKEN_FILE, 'r') as f:
            data = json.load(f)
            # 이전에 저장한 키값인 'accessToken'으로 가져옵니다.
            return data.get("accessToken")
    except Exception as e:
        print(f"❌ [Error] 토큰 파일을 읽는 중 오류 발생: {e}")
        return None

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)

print("📸 [System] 카메라 연결 시도 (세로 모드 준비)...")

# 라즈베리파이 카메라용 GStreamer 파이프라인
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

def correct_white_balance(image):
    result = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    avg_a = np.average(result[:, :, 1])
    avg_b = np.average(result[:, :, 2])
    result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result = cv2.cvtColor(result, cv2.COLOR_LAB2BGR)
    return result

def upload_photo(filepath):
    print(f"📡 업로드 시작: {filepath}")
    
    # 2. 파일에서 실시간으로 토큰 로드 (하드코딩 제거)
    token = load_token()
    if not token:
        print("❌ [Abort] 유효한 토큰이 없어 업로드를 중단합니다.")
        return
    
    headers = {
        "Authorization": f"Bearer {token}"
    }

    post_data = {
        "title": "스마트 거울 촬영",
        "content": "스마트 거울에서 촬영된 사진입니다."
    }

    try:
        with open(filepath, 'rb') as img_file:
            files = {
                'image': (os.path.basename(filepath), img_file, 'image/jpeg'),
                'post': ('post.json', json.dumps(post_data), 'application/json') 
            }

            response = requests.post(BACKEND_URL, headers=headers, files=files)
            
            if response.status_code in [200, 201]:
                print("✅ 업로드 성공!")
            else:
                print(f"❌ 업로드 실패 (Status: {response.status_code})")
                print(f"에러 메시지: {response.text}")

    except Exception as e:
        print(f"❌ 전송 중 에러 발생: {str(e)}")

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

        frame = correct_white_balance(frame)
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        frame = cv2.flip(frame, 1)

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
                                print(f"\n📸 촬영됨: {filename}")
                                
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