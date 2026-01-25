# camera_utils.py
import cv2
import numpy as np

def process_frame(frame):
    """색감 보정, 회전, 반전 처리를 한 번에 수행"""
    # 1. 색감 보정
    result = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    avg_a = np.average(result[:, :, 1])
    avg_b = np.average(result[:, :, 2])
    result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result = cv2.cvtColor(result, cv2.COLOR_LAB2BGR)
    
    # 2. 회전 및 반전
    result = cv2.rotate(result, cv2.ROTATE_90_CLOCKWISE)
    result = cv2.flip(result, 1) # 거울 모드
    return result