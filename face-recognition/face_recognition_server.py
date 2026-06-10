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
from flask_cors import CORS  # 支援 CORS 跨域請求

# ---------------------------------------------------------------------------
# 設定（透過環境變數覆寫，預設值僅供本機開發使用）
# ---------------------------------------------------------------------------
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")          # 請以環境變數提供密碼
DB_NAME = os.getenv("DB_NAME", "ganai_database")

SERIAL_PORT = os.getenv("FACE_SERIAL_PORT", "COM7")  # PC 端串口
SERIAL_BAUD = int(os.getenv("FACE_SERIAL_BAUD", "9600"))
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "1"))

# 車主照片基準目錄：資料庫儲存相對路徑（user_images/...），以 web/ 為根目錄解析
WEB_ROOT = os.getenv(
    "WEB_ROOT",
    os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")),
)


# 初始化串口連接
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

# 初始化 Flask 應用程式
app = Flask(__name__)
CORS(app)  # 允許所有來源的跨域請求

# 閥值參數（可調整）
FACE_DISTANCE_THRESHOLD = 0.35  # 可以根據需求調整此值
TOLERANCE = 0.6  # tolerance 用來調整匹配的嚴格度，數值越小，匹配越嚴格

# 全局變量
user_encoding = None
user_id = None  # 改為使用 user_id
video_capture = None
recognition_result = None  # 儲存人臉辨識結果
gunmove_result = False  # 儲存充電槍拔除辨識結果
listening = True  # 用於控制 main_control 的旗標
A_gunmove_result = None

# 初始化資料庫連接
@app.route('/start_service', methods=['GET', 'POST'])
def start_service():
    global user_encoding, user_id, video_capture, recognition_result, listening
    user_id = request.json.get('user_id')
    if not user_id:
        return jsonify({"message": "未找到使用者 ID，請先登入！"}), 400

    # 串口未連接時直接回報，避免後續流程崩潰
    if ser is None:
        return jsonify({"message": "串口未連接，請檢查硬體連線"}), 500

    print(f"接收到前端資訊，使用者 ID: {user_id}")

    try:
        db = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        cursor = db.cursor()
        print("資料庫連接成功！")
    except mysql.connector.Error as err:
        print(f"資料庫連接失敗: {err}")
        return jsonify({"message": "資料庫連接失敗"}), 500

    # 查詢使用者圖片路徑
    query = "SELECT User_Photo FROM ganai_user WHERE User_ID = %s"
    cursor.execute(query, (user_id,))
    result = cursor.fetchone()

    if result and result[0]:
        user_photo_path = os.path.join(WEB_ROOT, result[0])
        if not os.path.exists(user_photo_path):
            return jsonify({"message": f"找不到使用者圖片：{user_photo_path}"}), 400
    else:
        return jsonify({"message": "未找到使用者圖片資料"}), 400

    # 載入使用者的圖片並進行臉部編碼
    user_image = face_recognition.load_image_file(user_photo_path)
    user_encodings = face_recognition.face_encodings(user_image)

    if user_encodings:
        user_encoding = user_encodings[0]
    else:
        print("未能檢測到使用者的臉部")
        return jsonify({"message": "未能檢測到使用者的臉部，請上傳包含清晰臉部的照片"}), 400

    # 重置辨識結果
    recognition_result = "No Face Detected"
    main_control()
    return jsonify({"message": "人臉識別服務已啟動"})

#主要控制
def main_control():
    global video_capture, gunmove_result, A_gunmove_result
    ser.reset_input_buffer()
    while listening:  # 只有在 listening 為 True 時才執行
        if ser.in_waiting > 0:
            signal = ser.readline().decode('utf-8').strip()
            print(f"從樹莓派接收到訊號: {signal}")
            # 嘗試解析 JSON

            try:
                parsed_signal = json.loads(signal)  # 解析 JSON 資料

                if parsed_signal.get("type") == "HUMANPARA" and parsed_signal.get("message") == "detected":
                    # 提取 body_sign
                    body_sign = parsed_signal.get("body_sign", "未知")
                    print(f"收到 HUMANPARA 訊號，人體參數: {body_sign}")
                    start_time = time.time()

                    while listening:
                        # 確認是否超過三秒
                        if time.time() - start_time > 3:
                            print("已運行三秒，結束迴圈")
                            break  # 終止迴圈

                        if ser and ser.in_waiting > 0:  # 檢查串口是否有資料
                            signal = ser.readline().decode('utf-8').strip()
                            print(f"從樹莓派接收到訊號2: {signal}")
                            parsed_signal = json.loads(signal)  # 解析為 JSON 格式

                            if parsed_signal.get("Gun_Move") == "Gun_Move":
                                print("收到 Gun_Move 訊號")
                                gunmove_result = True
                                A_gunmove_result = "move"

                   # 啟動攝像頭進行人臉識別
                    if video_capture is None:
                        video_capture = cv2.VideoCapture(CAMERA_INDEX)
                        threading.Thread(target=run_face_recognition, daemon=True).start()  # 設置為 daemon 線程，確保程式結束時能自動關閉

                    return

            except json.JSONDecodeError:
                print("無法解析為 JSON，跳過該訊號")
        else:
            time.sleep(0.05)  # 無資料時稍作等待，避免空轉佔用 CPU

# 新增 API 端點來獲取辨識結果
@app.route('/get_recognition_result', methods=['GET'])
def get_recognition_result():
    global recognition_result, gunmove_result, A_gunmove_result
    return jsonify({"result": recognition_result, "gunmove_result": A_gunmove_result}), 200

# 啟動人臉識別的函數
def run_face_recognition():
    global user_encoding, user_id, video_capture, recognition_result, gunmove_result, A_gunmove_result
    known_face_encodings = [user_encoding]
    known_face_names = [user_id]
    process_this_frame = True

    start_time = time.time()  # 記錄開始時間

    while True:
        if time.time() - start_time > 20:
            print("人臉識別服務已在20秒後停止")
            break

        ret, frame = video_capture.read()
        if not ret:
            break

        if process_this_frame:
            rgb_frame = frame[:, :, ::-1]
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
                    name = "Unknown"

                    if matches[best_match_index] and face_distances[best_match_index] < FACE_DISTANCE_THRESHOLD:
                        name = known_face_names[best_match_index]
                        recognition_result = name
                    else:
                        recognition_result = "Unknown"

                    print(f"辨識結果：{name}, 距離：{face_distances[best_match_index]:.2f}")
                    face_names.append(name)

        process_this_frame = not process_this_frame

        for (top, right, bottom, left), name in zip(face_locations, face_names):
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)

        #cv2.imshow("Video", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    video_capture.release()
    cv2.destroyAllWindows()
    video_capture = None
    recognition_result = "No Face Detected"
    gunmove_result = False
    A_gunmove_result = None
    main_control()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
