import cv2
from pyzbar import pyzbar
import requests
import json
import os
import sys
import time

# --- 설정 구간 ---
BACKEND_URL = "https://o-cean-api.duckdns.org/qr/auth/verify"
TOKEN_FILE = "device_token.json"

# GStreamer 파이프라인 (기존 성공 코드 그대로 사용)
gst_pipeline = (
    "libcamerasrc ! "
    "video/x-raw, width=640, height=480, format=NV12 ! " 
    "videoconvert ! "
    "video/x-raw, format=(string)BGR ! "
    "appsink drop=1"
)

def save_device_token(token):
    with open(TOKEN_FILE, 'w') as f:
        json.dump({"accessToken": token}, f)
    print(f"✅ [Auth] 장기 토큰 저장 완료: {TOKEN_FILE}")

def login_with_qr(qr_data):
    print(f"📡 [Auth] 서버 인증 시도 중... (Data: {qr_data})")
    try:
        response = requests.post(BACKEND_URL, json={"qrToken": qr_data}, timeout=5)
        if response.status_code == 200:
            token = response.json().get("accessToken")
            save_device_token(token)
            return True
        else:
            print(f"❌ [Error] 인증 실패 ({response.status_code}): {response.text}")
            return False
    except Exception as e:
        print(f"❌ [Error] 서버 연결 실패: {str(e)}")
        return False

# 카메라 초기화
print("📸 [System] QR 스캐너 시작 (Headless Mode)...")
cap = cv2.VideoCapture(gst_pipeline, cv2.CAP_GSTREAMER)

if not cap.isOpened():
    print("❌ [Error] 카메라 열기 실패!")
    sys.exit(1)

last_log_time = time.time()

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        # 회전 및 반전 (성공했던 코드 로직 일치)
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        frame = cv2.flip(frame, 1)

        # 흑백 전환하여 인식률 향상
        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # QR 코드 디코딩
        decoded_objects = pyzbar.decode(gray_frame)
        
        if decoded_objects:
            for obj in decoded_objects:
                qr_text = obj.data.decode('utf-8')
                print(f"🎯 [Success] QR 감지됨: {qr_text}")
                
                if login_with_qr(qr_text):
                    print("🎉 [System] 로그인 완료! 1년 토큰을 획득했습니다.")
                    cap.release()
                    sys.exit(0)
                else:
                    time.sleep(2) # 실패 시 재시도 간격
        else:
            # 2초마다 살아있음을 표시 (사용자 피드백)
            if time.time() - last_log_time > 2.0:
                print("📡 [System] QR 스캔 중... (카메라를 향해 QR을 보여주세요)")
                last_log_time = time.time()

except KeyboardInterrupt:
    print("\n👋 [System] 중단됨")

finally:
    cap.release()