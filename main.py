# main.py
import cv2
import time
import os
import sys
from config import GST_PIPELINE
from camera_utils import process_frame
from auth_manager import AuthManager
from gesture_detector import GestureDetector
from api_client import upload_photo

class OceanMirror:
    def __init__(self):
        # GStreamer를 통한 안정적인 카메라 로드
        self.cap = cv2.VideoCapture(GST_PIPELINE, cv2.CAP_GSTREAMER)
        self.auth = AuthManager()
        self.detector = GestureDetector()
        self.token = self.auth.load_token()
        self.mode = "MIRROR" if self.token else "QR_SCAN"
        self.ready_for_capture = False
        self.fist_time = 0
        self.last_log_time = time.time()

    def run(self):
        print(f"🚀 [Start] {self.mode} 모드로 시작")
        try:
            while True:
                ret, frame = self.cap.read()
                if not ret: continue

                processed = process_frame(frame)

                if self.mode == "QR_SCAN":
                    new_token = self.auth.scan_qr(processed)
                    if new_token:
                        self.token = new_token
                        self.mode = "MIRROR"
                        print("🎉 [Auth] 로그인 성공! 거울 모드로 전환합니다.")
                
                elif self.mode == "MIRROR":
                    status = self.detector.detect_status(processed)
                    self.handle_gesture(status, processed)

                # 주기적으로 살아있음을 알리는 로그 추가 (UX 개선)
                if time.time() - self.last_log_time > 5.0:
                    print(f"📡 [System] {self.mode} 작동 중...")
                    self.last_log_time = time.time()

        except KeyboardInterrupt:
            print("\n👋 [System] 사용자에 의해 프로그램이 종료되었습니다.")
        finally:
            self.cap.release()
            sys.exit(0)

    def handle_gesture(self, status, frame):
        if status == "READY":
            if not self.ready_for_capture:
                print("✋ [Gesture] READY! 주먹을 쥐면 촬영됩니다.")
                self.ready_for_capture = True
            self.fist_time = 0
        elif status == "FIST" and self.ready_for_capture:
            if self.fist_time == 0: 
                self.fist_time = time.time()
                print("✊ [Gesture] 촬영 카운트다운 시작...")
            
            if time.time() - self.fist_time > 1.0: # 1초 유지
                path = f"captures/ootd_{int(time.time())}.jpg"
                if not os.path.exists('captures'): os.makedirs('captures')
                cv2.imwrite(path, frame)
                print(f"📸 [Action] 촬영 완료: {path}")
                
                # 저장된 토큰을 사용하여 서버에 사진 업로드
                if upload_photo(path, self.token):
                    print("✅ [API] 서버 업로드 성공!")
                
                self.ready_for_capture = False
                self.fist_time = 0
        elif status == "WAITING" and self.ready_for_capture:
            # 손을 치우면 준비 상태 해제
            # self.ready_for_capture = False
            pass

if __name__ == "__main__":
    OceanMirror().run()