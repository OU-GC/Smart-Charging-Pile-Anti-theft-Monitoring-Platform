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
│   └── serial_bridge.py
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
├── .env.example                 # Environment variable template for the Python service
└── .gitignore
```

---

## Requirements

- **Arduino**: Arduino IDE, with the `humanstaticLite` and `SoftwareSerial` libraries installed.
- **Raspberry Pi**: Python 3, `pyserial`.
- **PC face recognition**: Python 3, a camera; see `face-recognition/requirements.txt` for packages.
  - `face_recognition` depends on `dlib`; on Windows you may need CMake and Visual C++ Build Tools first.
- **Web platform**: PHP 8+ (with PDO MySQL), MySQL / MariaDB.

---

## Installation and Usage

### 1. Database

```bash
mysql -u root -p < database/schema.sql
```

### 2. Web Platform (PHP)

```bash
cd web
cp includes/config.example.php includes/config.php   # Edit to fill in database credentials
php -S 0.0.0.0:8000                                   # Or deploy to Apache / Nginx
```
Browse to `http://localhost:8000/` (home page index.html). Create an account on the registration page first (the database ships without a default account); after logging in you can upload owner photos.

### 3. PC Face Recognition Service

```bash
cd face-recognition
pip install -r requirements.txt
# Provide the database password and serial port via environment variables (see .env.example in the project root)
python face_recognition_server.py   # Listens on http://0.0.0.0:5000
```

The service reads owner photos using the relative paths stored in the database (`user_images/...`), using `../web` as the base directory by default. If the web directory is not in the default location, set the base directory with the `WEB_ROOT` environment variable.

### 4. Raspberry Pi Serial Bridge

```bash
cd raspberry-pi
python serial_bridge.py
```

### 5. Arduino

Open `radar/radar.ino` in the Arduino IDE (the `.ino` file name must match its containing folder), install the dependent libraries, and upload it to the board.

---

## Configuration

Sensitive information is always provided through config files / environment variables and is never hard-coded:

- **PHP**: Copy `web/includes/config.example.php` to `web/includes/config.php` (excluded by `.gitignore`).
- **Python**: Set environment variables per `.env.example` (`DB_PASS`, serial port, camera index, etc.).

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
