# api_client.py
import requests
import json
import os
from config import BACKEND_URL

def upload_photo(filepath, token):
    headers = {"Authorization": f"Bearer {token}"}
    post_data = {"title": "스마트 거울 촬영", "content": "촬영된 사진입니다."}
    
    try:
        with open(filepath, 'rb') as f:
            files = {
                'image': (os.path.basename(filepath), f, 'image/jpeg'),
                'post': ('post.json', json.dumps(post_data), 'application/json')
            }
            res = requests.post(BACKEND_URL, headers=headers, files=files)
            return res.status_code in [200, 201]
    except Exception as e:
        print(f"❌ [API] 전송 실패: {e}")
        return False