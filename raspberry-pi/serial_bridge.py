import os
import json
import time
import subprocess

import serial

# ---------------------------------------------------------------------------
# 串口設定（可用環境變數覆寫）
# ---------------------------------------------------------------------------
serial_port = os.getenv("RADAR_SERIAL_PORT", "/dev/ttyACM1")  # Arduino 串口名稱
baud_rate = int(os.getenv("RADAR_SERIAL_BAUD", "115200"))
pc_serial_port = os.getenv("PC_SERIAL_PORT", "/dev/serial0")  # 對 PC 的串口名稱
pc_baud_rate = int(os.getenv("PC_SERIAL_BAUD", "9600"))

ser = None
pc_ser = None
camera_process = None

# 重試機制配置
MAX_RETRY = 5
RETRY_DELAY = 2  # 秒

# 打開串口連接的函數
def open_serial():
    global ser, pc_ser
    retry_count = 0
    while retry_count < MAX_RETRY:
        try:
            ser = serial.Serial(serial_port, baud_rate, timeout=1)
            pc_ser = serial.Serial(pc_serial_port, pc_baud_rate, timeout=1)
            print(f"串口已打開: {ser.is_open}, PC_face串口已打開: {pc_ser.is_open}")
            return
        except Exception as e:
            print(f"無法打開串口 (重試 {retry_count + 1}/{MAX_RETRY}): {e}")
            retry_count += 1
            time.sleep(RETRY_DELAY)
    print("多次重試後串口無法打開，請檢查硬體連接。")

# 打開相機的函數
def open_camera():
    global camera_process
    if camera_process is None or camera_process.poll() is not None:
        print("啟動相機...")
        camera_process = subprocess.Popen(["libcamera-hello", "-t", "0"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        print("相機已啟動，無需重新啟動。")

# 關閉相機的函數
def close_camera():
    global camera_process
    if camera_process is not None and camera_process.poll() is None:
        print("關閉相機...")
        camera_process.terminate()
        camera_process.wait()  # 確保資源完全釋放
        camera_process = None

# 驗證 JSON 資料的函數
def is_valid_json(data):
    try:
        json.loads(data)
        return True
    except json.JSONDecodeError:
        return False

# 向 PC 發送訊號的函數
def send_signal_to_pc(signal_type, body_sign):
    if pc_ser:

        try:
            json_signal = {
                "type": signal_type,
                "message": "detected",
                "body_sign": body_sign
            }
            pc_ser.write((json.dumps(json_signal) + '\n').encode('utf-8'))
            print(f"已向 PC 發送訊號: {json_signal}")

        except Exception as e:
            print(f"發送訊號失敗: {e}")

# 向 PC 發送 gun 訊號的函數
def send_signal_to_pc_gun():
    if pc_ser:

        try:
            json_signal = {"Gun_Move": "Gun_Move"}
            pc_ser.write((json.dumps(json_signal) + '\n').encode('utf-8'))
            print(f"已向 PC 發送訊號: {json_signal}")

        except Exception as e:
            print(f"發送訊號失敗: {e}")

# 處理雷達數據的函數
def process_radar_data():
    while True:
        if ser and ser.in_waiting > 0:
            try:
                # 讀取 Arduino 傳回的 JSON 資料
                data = ser.readline().decode('utf-8').strip()
                print(f"收到資料: {data}")

                if not is_valid_json(data):
                    print("非 JSON 資料，跳過處理")
                    continue

                parsed_data = json.loads(data)
                status = parsed_data.get("status")
                status_gun = parsed_data.get("Gun_Move")
                if status == "SOMEONE":
                    print("檢測到有人")
                    # open_camera()
                elif status == "NOONE":
                    print("檢測到無人")
                    # close_camera()
                elif status == "HUMANPARA":
                    body_sign = parsed_data.get("body_sign", "未知")
                    print(f"人體參數: {body_sign}")
                    # open_camera()
                    send_signal_to_pc("HUMANPARA", body_sign)
                elif status == "DETAILMESSAGE":
                    print(f"靜態值: {parsed_data.get('static_val', '未知')}")
                    print(f"靜態距離: {parsed_data.get('dis_static', '未知')} m")
                    print(f"動態值: {parsed_data.get('dynamic_val', '未知')}")
                    print(f"移動距離: {parsed_data.get('dis_move', '未知')} m")
                    print(f"移動速度: {parsed_data.get('speed', '未知')} m/s")

                else:
                    print("未知狀態")
                    # close_camera()

                if status_gun == "Gun_Move":
                    print('gun遭遇風險')
                    send_signal_to_pc_gun()

            except Exception as e:
                print(f"資料接收錯誤: {e}")
        else:
            time.sleep(0.1)

# 主程序入口
try:
    open_serial()
    if ser:
        process_radar_data()
except KeyboardInterrupt:
    print("程式中斷")
finally:
    if ser:
        close_camera()
        ser.close()
    if pc_ser:
        pc_ser.close()
