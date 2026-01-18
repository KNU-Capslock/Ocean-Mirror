import cv2
import mediapipe as mp
import time

# --- 설정 구간 ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7
)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)

# 상태 변수들
is_ready = False       # 손을 폈는지 확인 (준비 상태)
fist_start_time = 0    # 주먹을 쥐기 시작한 시간
capture_delay = 0.5    # 1초 딜레이 설정
last_capture_time = 0  # 쿨타임용

print("시스템 시작: 손을 폈다가 -> 주먹을 쥐고 1초 기다리세요!")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # 1. 거울 모드 & 색상 변환
    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    result = hands.process(rgb_frame)
    
    # 기본 화면 텍스트
    status_text = "Show Hand"
    color = (200, 200, 200)

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            lm = hand_landmarks.landmark
            
            # --- 손가락 상태 판별 (4손가락) ---
            fingers_open = []
            # 검지(8), 중지(12), 약지(16), 소지(20)가 각 관절보다 위에 있는지 확인
            if lm[8].y < lm[6].y: fingers_open.append(1)
            else: fingers_open.append(0)
            
            if lm[12].y < lm[10].y: fingers_open.append(1)
            else: fingers_open.append(0)
            
            if lm[16].y < lm[14].y: fingers_open.append(1)
            else: fingers_open.append(0)
            
            if lm[20].y < lm[18].y: fingers_open.append(1)
            else: fingers_open.append(0)
            
            total_open = sum(fingers_open)

            # --- 로직 구현 ---
            
            # 1. 손을 폈을 때 (Reset)
            if total_open >= 4:
                is_ready = True
                fist_start_time = 0  # 타이머 초기화
                status_text = "READY (Open)"
                color = (0, 255, 255) # 노란색
            
            # 2. 주먹을 쥐었을 때 (Trigger)
            elif total_open == 0:
                if is_ready:
                    # 주먹을 처음 쥐었으면 시간 기록 시작
                    if fist_start_time == 0:
                        fist_start_time = time.time()
                    
                    # 흐른 시간 계산
                    elapsed_time = time.time() - fist_start_time
                    
                    if elapsed_time >= capture_delay:
                        # 1초 지남 -> 촬영!
                        current_time = time.time()
                        if current_time - last_capture_time > 2.0:
                            print("찰칵! (Captured)")
                            filename = f"captures/ootd_{int(current_time)}.jpg"  # captures 폴더 안에 저장
                            cv2.imwrite(filename, frame)
                            
                            status_text = "CAPTURED!"
                            color = (0, 0, 255) # 빨간색
                            
                            # 촬영 후 초기화
                            is_ready = False
                            fist_start_time = 0
                            last_capture_time = current_time
                    else:
                        # 1초 안 지남 -> 대기 중 표시
                        progress = int(elapsed_time * 100)
                        status_text = f"Hold it... {progress}%"
                        color = (0, 165, 255) # 주황색
                else:
                    status_text = "Open hand first!"
                    color = (100, 100, 255)
            
            # 3. 애매한 손동작 (타이머 리셋)
            else:
                fist_start_time = 0

    # 텍스트 출력
    cv2.putText(frame, status_text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 
                1, color, 2, cv2.LINE_AA)
    
    cv2.imshow("Ocean Smart Mirror", frame)
    
    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()