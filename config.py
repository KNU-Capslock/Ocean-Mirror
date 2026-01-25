BACKEND_URL = "https://o-cean-api.duckdns.org/posts"
QR_VERIFY_URL = "https://o-cean-api.duckdns.org/qr/auth/verify"
TOKEN_FILE = "device_token.json"

# GStreamer 파이프라인 설정
GST_PIPELINE = (
    "libcamerasrc ! "
    "video/x-raw, width=640, height=480, format=NV12 ! " 
    "videoconvert ! "
    "video/x-raw, format=(string)BGR ! "
    "appsink drop=1"
)