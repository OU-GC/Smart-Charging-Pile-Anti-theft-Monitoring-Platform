import os
import json
import threading
import time

import cv2
import numpy as np
import face_recognition
import mysql.connector
import serial
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration (override with environment variables; defaults are for local development)
# ---------------------------------------------------------------------------
# Load .env from the project root; variables already set in the environment take precedence.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASS", "")
DB_NAME = os.getenv("DB_NAME", "ganai_database")

SERIAL_PORT = os.getenv("FACE_SERIAL_PORT", "COM7")       # Serial port wired to the Raspberry Pi
SERIAL_BAUD = int(os.getenv("FACE_SERIAL_BAUD", "9600"))
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "1"))        # OpenCV camera index

# Base directory for owner photos; the database stores paths relative to web/ (user_images/...)
WEB_ROOT = os.getenv(
    "WEB_ROOT",
    os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")),
)


# Open the serial port that receives events from the Raspberry Pi
def open_serial_connection():
    try:
        ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=1)
        print("PC 串口已打開")
        print(f"串口狀態: {ser.is_open}, 波特率: {ser.baudrate}, 超時: {ser.timeout}")
        return ser
    except Exception as e:
        print(f"無法打開串口: {e}")
        return None

ser = open_serial_connection()

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from the dashboard page

# Face-matching thresholds (tunable)
FACE_DISTANCE_THRESHOLD = 0.35  # Maximum face distance accepted as the owner
TOLERANCE = 0.6                 # compare_faces() tolerance; lower is stricter

# Result for a face that is not the owner. It contains a space, so it can never equal
# a user ID (register.php allows letters and digits only).
UNKNOWN_FACE = "Unknown Face"

# Shared state
user_encoding = None       # Face encoding of the logged-in owner
user_id = None             # User ID of the logged-in owner
video_capture = None
recognition_result = None  # "No Face Detected", UNKNOWN_FACE or the owner's user ID
gunmove_result = False     # True once the charging connector has been unplugged
listening = True           # Keeps main_control() running
A_gunmove_result = None    # "move" once the connector has been unplugged; sent to the dashboard
worker_thread = None       # Background thread running main_control()
worker_lock = threading.Lock()

# Called by the dashboard on load: encode the owner's photo and make sure the radar listener is running
@app.route('/start_service', methods=['GET', 'POST'])
def start_service():
    global user_encoding, user_id, recognition_result, worker_thread
    request_user_id = request.json.get('user_id')
    if not request_user_id:
        return jsonify({"message": "未找到使用者 ID，請先登入！"}), 400

    # Fail early if the serial port is not available
    if ser is None:
        return jsonify({"message": "串口未連接，請檢查硬體連線"}), 500

    print(f"接收到前端資訊，使用者 ID: {request_user_id}")

    try:
        db = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        cursor = db.cursor()
        print("資料庫連接成功！")
    except mysql.connector.Error as err:
        print(f"資料庫連接失敗: {err}")
        return jsonify({"message": "資料庫連接失敗"}), 500

    # Look up the owner's photo path
    query = "SELECT User_Photo FROM ganai_user WHERE User_ID = %s"
    cursor.execute(query, (request_user_id,))
    result = cursor.fetchone()
    cursor.close()
    db.close()

    if result and result[0]:
        user_photo_path = os.path.join(WEB_ROOT, result[0])
        if not os.path.exists(user_photo_path):
            return jsonify({"message": f"找不到使用者圖片：{user_photo_path}"}), 400
    else:
        return jsonify({"message": "未找到使用者圖片資料"}), 400

    # Load the photo and compute the owner's face encoding
    user_image = face_recognition.load_image_file(user_photo_path)
    user_encodings = face_recognition.face_encodings(user_image)

    if not user_encodings:
        print("未能檢測到使用者的臉部")
        return jsonify({"message": "未能檢測到使用者的臉部，請上傳包含清晰臉部的照片"}), 400

    # Update the owner's ID and encoding together, only after both are known to be valid
    user_id = request_user_id
    user_encoding = user_encodings[0]
    recognition_result = "No Face Detected"

    # Keep a single listener in the background, so this request returns at once and
    # reloading the dashboard does not start a second reader on the same serial port
    with worker_lock:
        if worker_thread is None or not worker_thread.is_alive():
            worker_thread = threading.Thread(target=main_control, daemon=True)
            worker_thread.start()

    return jsonify({"message": "人臉識別服務已啟動"})

# Read one line from the Raspberry Pi; returns the parsed JSON object, or None if it is not one
def read_signal():
    line = ser.readline().decode('utf-8', errors='ignore').strip()
    print(f"從樹莓派接收到訊號: {line}")
    try:
        signal = json.loads(line)
    except json.JSONDecodeError:
        print("無法解析為 JSON，跳過該訊號")
        return None
    return signal if isinstance(signal, dict) else None

# Read all pending lines and record a Gun_Move (connector unplugged) event if one arrived
def check_gun_move():
    global gunmove_result, A_gunmove_result
    while ser.in_waiting > 0:
        signal = read_signal()
        if signal and signal.get("Gun_Move") == "Gun_Move":
            print("收到 Gun_Move 訊號")
            gunmove_result = True
            A_gunmove_result = "move"

# Background loop: wait for a HUMANPARA event from the Raspberry Pi, listen for Gun_Move
# for 3 seconds, then run face recognition; repeat
def main_control():
    ser.reset_input_buffer()
    while listening:
        if ser.in_waiting == 0:
            time.sleep(0.05)  # Avoid busy-waiting when no data is pending
            continue

        signal = read_signal()
        if not signal or signal.get("type") != "HUMANPARA" or signal.get("message") != "detected":
            continue

        print(f"收到 HUMANPARA 訊號，人體參數: {signal.get('body_sign', '未知')}")

        # Listen for a Gun_Move event for 3 seconds
        start_time = time.time()
        while listening and time.time() - start_time <= 3:
            check_gun_move()
            time.sleep(0.05)
        print("已運行三秒，結束迴圈")

        run_face_recognition()
        ser.reset_input_buffer()

# Polled by the dashboard once per second
@app.route('/get_recognition_result', methods=['GET'])
def get_recognition_result():
    return jsonify({"result": recognition_result, "gunmove_result": A_gunmove_result}), 200

# Compare camera frames with the owner's face for 20 seconds, watching for Gun_Move at the same time
def run_face_recognition():
    global video_capture, recognition_result, gunmove_result, A_gunmove_result
    known_face_encodings = [user_encoding]
    known_face_names = [user_id]
    process_this_frame = True  # Process every other frame to save time

    video_capture = cv2.VideoCapture(CAMERA_INDEX)
    start_time = time.time()

    while True:
        if time.time() - start_time > 20:
            print("人臉識別服務已在20秒後停止")
            break

        # The connector can be unplugged at any point during recognition
        check_gun_move()

        ret, frame = video_capture.read()
        if not ret:
            print("無法讀取相機畫面，請檢查 CAMERA_INDEX")
            break

        if process_this_frame:
            rgb_frame = frame[:, :, ::-1]  # OpenCV BGR to RGB
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            if not face_locations:
                recognition_result = "No Face Detected"
                print("未辨識到人臉")
                print("參數控制", gunmove_result, A_gunmove_result)
                face_names = []
            else:
                face_names = []
                for face_encoding in face_encodings:
                    matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=TOLERANCE)
                    face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
                    best_match_index = np.argmin(face_distances)
                    name = UNKNOWN_FACE

                    if matches[best_match_index] and face_distances[best_match_index] < FACE_DISTANCE_THRESHOLD:
                        name = known_face_names[best_match_index]

                    print(f"辨識結果：{name}, 距離：{face_distances[best_match_index]:.2f}")
                    face_names.append(name)

                # A stranger anywhere in the frame takes priority over the owner
                recognition_result = UNKNOWN_FACE if UNKNOWN_FACE in face_names else face_names[0]

        process_this_frame = not process_this_frame

        # Draw a labeled box around each face
        for (top, right, bottom, left), name in zip(face_locations, face_names):
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)

        # Uncomment to show a live preview window while debugging
        # cv2.imshow("Video", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Release the camera and reset the results
    video_capture.release()
    cv2.destroyAllWindows()
    video_capture = None
    recognition_result = "No Face Detected"
    gunmove_result = False
    A_gunmove_result = None

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
