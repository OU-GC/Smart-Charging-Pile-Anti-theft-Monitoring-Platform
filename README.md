# Smart Charging Pile Anti-theft Monitoring Platform

> An EV charging pile anti-theft system that integrates millimeter-wave radar, face recognition, and a web monitoring dashboard.
> Graduation Project.

When someone approaches a charging vehicle, the system detects the human body with a millimeter-wave radar, determines whether the charging connector has been unplugged, and uses a camera to perform face recognition to tell whether the person is the vehicle owner or a stranger. It reports the status (owner / stranger approaching / unauthorized unplugging alarm) to the web monitoring platform in real time.

---

## Architecture

```mermaid
graph LR
    subgraph SENSORS["Sensors"]
        direction TB
        CAM["Camera"]
        RADAR["mmWave Radar Module"]
        IR["Infrared Sensor"]
    end

    subgraph CTRL["Controllers"]
        direction TB
        PI["Raspberry Pi 4B"]
        ARD["Arduino UNO R3"]
    end

    subgraph SERVER["Server"]
        direction TB
        FR["Face Recognition Model"]
        DB[("Database")]
        UI["User Interface"]
    end

    BUZ["Passive Buzzer Module"]

    CAM --> PI
    RADAR --> ARD
    IR --> ARD
    PI <--> ARD
    PI <--> SERVER
    ARD --> BUZ
```

**Data flow**

| Connection | What flows |
| --- | --- |
| Camera → Raspberry Pi 4B | Video frames of the approaching person, for face recognition |
| mmWave Radar Module → Arduino UNO R3 | Human-presence detection |
| Infrared Sensor → Arduino UNO R3 | Charging-connector plug / unplug status |
| Arduino UNO R3 → Passive Buzzer Module | Alarm trigger when an unauthorized unplugging occurs |
| Raspberry Pi 4B ↔ Arduino UNO R3 | Serial link — sensor events go up, control commands come down |
| Raspberry Pi 4B ↔ Server | Uploads face images and status; receives recognition results (Database and UI live here) |

---

## Directory Structure

```
charging-pile-monitor/
├── radar/                       # Arduino mmWave radar firmware
│   └── radar.ino                # File name must match the folder name (Arduino requirement)
├── raspberry-pi/                # Raspberry Pi serial bridge
│   ├── serial_bridge.py
│   └── requirements.txt
├── face-recognition/            # PC-side face recognition service (Flask)
│   ├── face_recognition_server.py
│   └── requirements.txt
├── web/                         # PHP web monitoring platform
│   ├── index.html               # Home page
│   ├── login.php                # Login (form + verification)
│   ├── register.php             # Registration (form + account creation)
│   ├── dashboard.php            # Dashboard (photo upload + live recognition result)
│   ├── logout.php               # Logout
│   ├── includes/                # Shared PHP (not served as pages)
│   │   ├── db.php               #   Database connection
│   │   └── config.example.php   #   Config template (copy to config.php)
│   ├── assets/                  # css / js / img static resources
│   └── user_images/             # User photos (only default-avatar.jpg by default)
├── database/
│   └── schema.sql               # Database schema
├── docs/                        # Thesis / poster (attached separately)
├── .env.example                 # Settings template for both Python programs (copy to .env)
└── .gitignore
```

---

## Requirements

- **Arduino**: Arduino IDE and the MR24HPC1 radar library, which provides `humanstaticLite.h` (download link and install steps on [Seeed's MR24HPC1 wiki](https://wiki.seeedstudio.com/Radar_MR24HPC1/)). `SoftwareSerial` ships with the Arduino IDE and needs no install.
- **Raspberry Pi**: Python 3; packages in `raspberry-pi/requirements.txt`.
- **PC face recognition**: Python **3.9**, the version the project was developed and tested on (pinned packages such as numpy 1.23.5 do not install on Python 3.12 or later), and a USB camera; packages in `face-recognition/requirements.txt`.
  - `face_recognition` depends on `dlib`; on Windows you may need CMake and Visual C++ Build Tools first.
- **Web platform**: PHP 8+ (with PDO MySQL), MySQL / MariaDB.

---

## Hardware and Wiring

| Part | Role |
| --- | --- |
| Seeed Studio 24GHz mmWave Sensor – Human Static Presence Module Lite (MR24HPC1) | Detects people near the pile |
| Infrared sensor module with a digital output | Watches the charging connector; output goes LOW when triggered |
| Passive buzzer module | Local alarm |
| Arduino UNO R3 | Reads the sensors and drives the buzzer |
| Raspberry Pi 4B | Relays Arduino events to the PC |
| USB-to-TTL serial adapter, 3.3 V logic | Connects the Pi's UART to the PC |
| USB camera | Plugged into the PC for face recognition |

**Arduino UNO R3**

| Arduino pin | Connect to |
| --- | --- |
| A2 (SoftwareSerial RX) | Radar TX |
| A3 (SoftwareSerial TX) | Radar RX |
| D6 | Infrared sensor OUT |
| D7 | Passive buzzer signal |
| 5V, GND | Power for the radar, infrared sensor and buzzer |
| USB port | A USB port on the Raspberry Pi (shows up as `/dev/ttyACM*`) |

**Raspberry Pi 4B to PC**

| Raspberry Pi pin | USB-to-TTL adapter |
| --- | --- |
| GPIO14 / TXD (physical pin 8) | RX |
| GPIO15 / RXD (physical pin 10) | TX |
| GND (physical pin 6) | GND |

Plug the adapter into the PC and set `FACE_SERIAL_PORT` to its COM port. On the Pi, enable the UART and turn off the serial login console: `sudo raspi-config` → Interface Options → Serial Port, answer **No** to the login shell and **Yes** to the serial port hardware.

---

## Installation and Usage

Follow the steps in this order: the dashboard starts the face recognition service as soon as you log in, so the service and the serial bridge must already be running.

### 1. Database (PC)

```bash
mysql -u root -p < database/schema.sql
```

### 2. Arduino

Open `radar/radar.ino` in the Arduino IDE (the `.ino` file name must match its containing folder), install the radar library, and upload it to the board. Then connect the Arduino to the Raspberry Pi over USB.

### 3. Face Recognition Service (PC)

```bash
cp .env.example .env                  # In the project root; fill in DB_PASS, FACE_SERIAL_PORT, CAMERA_INDEX
cd face-recognition
pip install -r requirements.txt
python face_recognition_server.py     # Listens on http://0.0.0.0:5000
```

The service reads owner photos using the relative paths stored in the database (`user_images/...`), using `../web` as the base directory by default. If the web directory is not in the default location, set `WEB_ROOT` to its absolute path.

### 4. Raspberry Pi Serial Bridge

```bash
cp .env.example .env                  # In the project root on the Pi; set RADAR_SERIAL_PORT, PC_SERIAL_PORT
cd raspberry-pi
python3 -m venv .venv && source .venv/bin/activate   # Required on Raspberry Pi OS Bookworm and later
pip install -r requirements.txt
python serial_bridge.py
```

### 5. Web Platform (PHP, on the PC)

```bash
cd web
cp includes/config.example.php includes/config.php                    # Edit to fill in database credentials
php -d upload_max_filesize=10M -d post_max_size=12M -S 0.0.0.0:8000   # Or deploy to Apache / Nginx
```

Browse to `http://localhost:8000/` (home page index.html). Create an account on the registration page first (the database ships without a default account); after logging in you can upload owner photos.

---

## Configuration

Sensitive information is always provided through config files / environment variables and is never hard-coded:

- **PHP**: Copy `web/includes/config.example.php` to `web/includes/config.php` (excluded by `.gitignore`).
- **Python**: Copy `.env.example` to `.env` in the project root (excluded by `.gitignore`) and fill in `DB_PASS`, serial ports, camera index, etc. Both Python programs load it on startup; variables already set in the shell take precedence.

---

## Notes and Limitations

> This project is a graduation-project demo for educational purposes and is not a production-ready product.

- Passwords are stored as bcrypt hashes; plaintext passwords are never stored.
- Photo uploads accept JPG / PNG only (10 MB max); file names are regenerated by the system, and PHP execution is disabled in the upload directory.
- The forms do not implement CSRF protection and the site does not enforce HTTPS; harden these before any production deployment.
- Recognition parameters such as the face-match distance threshold and recognition duration are configurable.
- Serial port names (`COM7`, `/dev/ttyACM1`, `/dev/serial0`) must be adjusted to your actual hardware.
- To protect privacy, real owner photos are not shipped with the code; please upload your own test photos.

---

## License

This project is released under the [Apache License 2.0](LICENSE).
