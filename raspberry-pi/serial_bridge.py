import os
import json
import time
import subprocess

import serial
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Serial port settings (override with environment variables)
# ---------------------------------------------------------------------------
# Load .env from the project root; variables already set in the environment take precedence.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))

serial_port = os.getenv("RADAR_SERIAL_PORT", "/dev/ttyACM1")  # Arduino, over USB
baud_rate = int(os.getenv("RADAR_SERIAL_BAUD", "115200"))
pc_serial_port = os.getenv("PC_SERIAL_PORT", "/dev/serial0")  # PC, over the UART
pc_baud_rate = int(os.getenv("PC_SERIAL_BAUD", "9600"))

ser = None
pc_ser = None
camera_process = None

# Retry settings for opening the serial ports
MAX_RETRY = 5
RETRY_DELAY = 2  # seconds

# Open both serial ports, retrying up to MAX_RETRY times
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
            # Close the Arduino port if only it opened, so a failed start does not run with no PC link
            if ser:
                ser.close()
                ser = None
            retry_count += 1
            time.sleep(RETRY_DELAY)
    print("多次重試後串口無法打開，請檢查硬體連接。")

# Start the Pi camera preview unless it is already running
def open_camera():
    global camera_process
    if camera_process is None or camera_process.poll() is not None:
        print("啟動相機...")
        camera_process = subprocess.Popen(["libcamera-hello", "-t", "0"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        print("相機已啟動，無需重新啟動。")

# Stop the Pi camera preview
def close_camera():
    global camera_process
    if camera_process is not None and camera_process.poll() is None:
        print("關閉相機...")
        camera_process.terminate()
        camera_process.wait()  # Wait until the camera is released
        camera_process = None

# Return True if data is a valid JSON string
def is_valid_json(data):
    try:
        json.loads(data)
        return True
    except json.JSONDecodeError:
        return False

# Forward a radar event (e.g. HUMANPARA) to the PC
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

# Forward a Gun_Move (connector unplugged) event to the PC
def send_signal_to_pc_gun():
    if pc_ser:

        try:
            json_signal = {"Gun_Move": "Gun_Move"}
            pc_ser.write((json.dumps(json_signal) + '\n').encode('utf-8'))
            print(f"已向 PC 發送訊號: {json_signal}")

        except Exception as e:
            print(f"發送訊號失敗: {e}")

# Read JSON events from the Arduino and forward HUMANPARA and Gun_Move to the PC
def process_radar_data():
    while True:
        if ser and ser.in_waiting > 0:
            try:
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

                elif status_gun != "Gun_Move":
                    print("未知狀態")
                    # close_camera()

                if status_gun == "Gun_Move":
                    print('gun遭遇風險')
                    send_signal_to_pc_gun()

            except Exception as e:
                print(f"資料接收錯誤: {e}")
        else:
            time.sleep(0.1)

# Entry point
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
