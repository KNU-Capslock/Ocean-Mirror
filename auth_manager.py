# auth_manager.py
import json
import os
import requests
from pyzbar import pyzbar
import cv2
import time
from config import QR_VERIFY_URL, TOKEN_FILE

class AuthManager:
    @staticmethod
    def load_token():
        if not os.path.exists(TOKEN_FILE): return None
        try:
            with open(TOKEN_FILE, 'r') as f:
                return json.load(f).get("accessToken")
        except: return None

    @staticmethod
    def save_token(token):
        with open(TOKEN_FILE, 'w') as f:
            json.dump({"accessToken": token}, f)
        print(f"✅ [Auth] 장기 토큰 저장 완료: {TOKEN_FILE}")

    def scan_qr(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        decoded = pyzbar.decode(gray)
        
        for obj in decoded:
            qr_data = obj.data.decode('utf-8')
            print(f"🎯 [QR] 감지됨: {qr_data}")
            
            try:
                # 서버 주소 및 포맷 확인
                res = requests.post(QR_VERIFY_URL, json={"qrToken": qr_data}, timeout=5)
                
                if res.status_code == 200:
                    token = res.json().get("accessToken")
                    if token:
                        self.save_token(token)
                        return token
                else:
                    # 💡 실패 원인을 출력하도록 수정
                    print(f"❌ [Auth] 인증 실패 ({res.status_code}): {res.text}")
                    # 중복 요청 방지를 위해 인식 후 잠시 대기
                    time.sleep(1)
                    
            except Exception as e:
                print(f"⚠️ [Auth] 통신 에러: {e}")
        return None