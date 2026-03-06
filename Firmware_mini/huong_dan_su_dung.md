# HÆ¯á»šNG DáºªN Sá»¬ Dá»¤NG Há»† THá»NG ÄIá»€U KHIá»‚N Há»’NG NGOáº I THÃ”NG MINH

## Má»¤C Lá»¤C

1. [Giá»›i thiá»‡u há»‡ thá»‘ng](#1-giá»›i-thiá»‡u-há»‡-thá»‘ng)
2. [YÃªu cáº§u há»‡ thá»‘ng](#2-yÃªu-cáº§u-há»‡-thá»‘ng)
3. [HÆ°á»›ng dáº«n cÃ i Ä‘áº·t](#3-hÆ°á»›ng-dáº«n-cÃ i-Ä‘áº·t)
4. [HÆ°á»›ng dáº«n sá»­ dá»¥ng](#4-hÆ°á»›ng-dáº«n-sá»­-dá»¥ng)
5. [Xá»­ lÃ½ sá»± cá»‘](#5-xá»­-lÃ½-sá»±-cá»‘)
6. [CÃ¢u há»i thÆ°á»ng gáº·p](#6-cÃ¢u-há»i-thÆ°á»ng-gáº·p)

---

## 1. GIá»šI THIá»†U Há»† THá»NG

### 1.1. Tá»•ng quan

Há»‡ thá»‘ng Ä‘iá»u khiá»ƒn há»“ng ngoáº¡i thÃ´ng minh lÃ  giáº£i phÃ¡p Smart Home cho phÃ©p báº¡n Ä‘iá»u khiá»ƒn cÃ¡c thiáº¿t bá»‹ gia dá»¥ng (Ä‘iá»u hÃ²a, tivi, quáº¡t...) tá»« xa thÃ´ng qua smartphone. Há»‡ thá»‘ng sá»­ dá»¥ng cÃ´ng nghá»‡ truyá»n thÃ´ng há»“ng ngoáº¡i (IR) káº¿t há»£p vá»›i káº¿t ná»‘i Internet Ä‘á»ƒ mang láº¡i tráº£i nghiá»‡m Ä‘iá»u khiá»ƒn tiá»‡n lá»£i, hiá»‡n Ä‘áº¡i.

### 1.2. TÃ­nh nÄƒng chÃ­nh

âœ… **Äiá»u khiá»ƒn tá»« xa**: Äiá»u khiá»ƒn thiáº¿t bá»‹ tá»« báº¥t ká»³ Ä‘Ã¢u cÃ³ Internet  
âœ… **Há»c lá»‡nh thÃ´ng minh**: Há»c lá»‡nh tá»« remote váº­t lÃ½ hiá»‡n cÃ³  
âœ… **Äa thiáº¿t bá»‹**: Má»™t Hub Ä‘iá»u khiá»ƒn nhiá»u thiáº¿t bá»‹  
âœ… **Preset sáºµn cÃ³**: HÆ¡n 16 hÃ£ng phá»• biáº¿n vá»›i 3 loáº¡i thiáº¿t bá»‹ (AC, TV, Fan)  
âœ… **Quáº£n lÃ½ theo phÃ²ng**: Tá»• chá»©c thiáº¿t bá»‹ theo tá»«ng phÃ²ng  
âœ… **Cáº­p nháº­t tá»« xa**: OTA firmware update khÃ´ng cáº§n can thiá»‡p váº­t lÃ½  
âœ… **Giao diá»‡n thÃ¢n thiá»‡n**: á»¨ng dá»¥ng mobile dá»… sá»­ dá»¥ng

### 1.3. ThÃ nh pháº§n há»‡ thá»‘ng

```
ðŸ“± á»¨ng dá»¥ng Mobile (Flutter)
        â†“ â†‘
ðŸ–¥ï¸ Backend Server (Flask + SQLite)
        â†“ â†‘
â˜ï¸ MQTT Broker (HiveMQ Cloud)
        â†“ â†‘
ðŸ”Œ ESP32 IR Hub (Pháº§n cá»©ng)
        â†“ â†‘
ðŸ“º Thiáº¿t bá»‹ gia dá»¥ng (AC, TV, Fan...)
```

---

## 2. YÃŠU Cáº¦U Há»† THá»NG

### 2.1. Pháº§n cá»©ng

#### ESP32 IR Hub
- **Vi Ä‘iá»u khiá»ƒn**: ESP32-S3 hoáº·c ESP32 (dual-core, WiFi)
- **IR LED**: LED phÃ¡t há»“ng ngoáº¡i 940nm
- **IR Receiver**: TSOP4838 hoáº·c tÆ°Æ¡ng Ä‘Æ°Æ¡ng
- **Nguá»“n**: 5V/1A qua USB
- **LED tráº¡ng thÃ¡i**: LED Ä‘Æ¡n sáº¯c
- **NÃºt Reset**: NÃºt nháº¥n

#### Smartphone
- **iOS**: iPhone 6s trá»Ÿ lÃªn, iOS 12+
- **Android**: Android 6.0 (API 23) trá»Ÿ lÃªn
- **RAM**: Tá»‘i thiá»ƒu 2GB
- **Dung lÆ°á»£ng**: 100MB trá»‘ng

### 2.2. Pháº§n má»m

- **Server**: 
  - Python 3.8+
  - Flask, Paho-MQTT, SQLite3
  - 512MB RAM, 5GB á»• cá»©ng
  - Linux/Windows/macOS

- **Firmware**: 
  - PlatformIO
  - Arduino Framework
  - ESP32 Board Support

### 2.3. Máº¡ng

- **WiFi**: 2.4GHz 802.11 b/g/n (ESP32 khÃ´ng há»— trá»£ 5GHz)
- **Internet**: 1 Mbps upload/download
- **Router**: Port forwarding náº¿u remote access
- **MQTT Broker**: HiveMQ Cloud hoáº·c tá»± host (Mosquitto)

---

## 3. HÆ¯á»šNG DáºªN CÃ€I Äáº¶T

### 3.1. CÃ i Ä‘áº·t ESP32 IR Hub

#### BÆ°á»›c 1: Chuáº©n bá»‹ pháº§n cá»©ng

**Danh sÃ¡ch linh kiá»‡n:**
- 1x ESP32-S3 DevKit
- 1x IR LED 940nm
- 1x IR Receiver TSOP4838
- 1x Transistor NPN (2N2222 hoáº·c BC547)
- 1x Äiá»‡n trá»Ÿ 100Î© (cho IR LED)
- 1x Äiá»‡n trá»Ÿ 10kÎ© (cho transistor)
- 1x LED (tráº¡ng thÃ¡i)
- 1x Äiá»‡n trá»Ÿ 220Î© (cho LED tráº¡ng thÃ¡i)
- 1x NÃºt nháº¥n
- DÃ¢y ná»‘i, breadboard hoáº·c PCB

**SÆ¡ Ä‘á»“ káº¿t ná»‘i:**

```
ESP32-S3           Linh kiá»‡n
â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
GPIO 12  â”€â”€â”€â”€â”€â”€â”€â”€â–º Transistor Base (qua R 10kÎ©)
                   Transistor Collector â”€â”€â”€â”€â–º IR LED Cathode
                   IR LED Anode â”€â”€â”€â”€â–º 5V (qua R 100Î©)
                   Transistor Emitter â”€â”€â”€â”€â–º GND

GPIO 14  â”€â”€â”€â”€â”€â”€â”€â”€â–º IR Receiver OUT
                   IR Receiver VCC â”€â”€â”€â”€â–º 3.3V
                   IR Receiver GND â”€â”€â”€â”€â–º GND

GPIO 4   â”€â”€â”€â”€â”€â”€â”€â”€â–º LED Anode (qua R 220Î©)
                   LED Cathode â”€â”€â”€â”€â–º GND

GPIO 16  â”€â”€â”€â”€â”€â”€â”€â”€â–º Button (má»™t Ä‘áº§u)
                   Button (Ä‘áº§u kia) â”€â”€â”€â”€â–º GND
                   GPIO 16 pull-up internal

GND      â”€â”€â”€â”€â”€â”€â”€â”€â–º Common Ground
5V       â”€â”€â”€â”€â”€â”€â”€â”€â–º 5V USB
3.3V     â”€â”€â”€â”€â”€â”€â”€â”€â–º 3.3V regulated
```

#### BÆ°á»›c 2: CÃ i Ä‘áº·t mÃ´i trÆ°á»ng phÃ¡t triá»ƒn

**2.1. CÃ i Ä‘áº·t PlatformIO**

- **VS Code**: CÃ i extension "PlatformIO IDE"
- **CLI**: 
  ```bash
  pip install platformio
  ```

**2.2. Clone source code**

```bash
git clone https://github.com/your-repo/smartir-firmware.git
cd smartir-firmware/Firmware
```

**2.3. Cáº¥u hÃ¬nh WiFi & MQTT**

Táº¡o file `include/config.h`:

```cpp
#ifndef CONFIG_H
#define CONFIG_H

// WiFi Configuration
#define WIFI_SSID "TenWiFiCuaBan"
#define WIFI_PASSWORD "MatKhauWiFi"

// MQTT Configuration
#define MQTT_HOST "your-broker.hivemq.cloud"
#define MQTT_PORT 8883
#define MQTT_USER "your-mqtt-username"
#define MQTT_PASS "YourPassword"
#define MQTT_CLIENT_ID "ir_hub_001"

// Device Configuration
#define DEVICE_ID "ir_hub_001"

#endif
```

#### BÆ°á»›c 3: BiÃªn dá»‹ch vÃ  upload

**3.1. Káº¿t ná»‘i ESP32 vá»›i mÃ¡y tÃ­nh qua USB**

**3.2. Chá»n Ä‘Ãºng cá»•ng COM/Serial**

```bash
# Windows
pio device list

# Linux/macOS
ls /dev/tty*
```

**3.3. Build vÃ  upload**

```bash
cd Firmware
pio run --target upload
```

**3.4. Kiá»ƒm tra Serial Monitor**

```bash
pio device monitor
```

Báº¡n sáº½ tháº¥y log:
```
[INFO] Booting...
[INFO] Connecting to WiFi: TenWiFiCuaBan
[INFO] WiFi connected. IP: 192.168.1.100
[INFO] Connecting to MQTT...
[INFO] MQTT connected
[INFO] System RUNNING
```

#### BÆ°á»›c 4: Test IR

**4.1. Test IR Transmitter**

DÃ¹ng camera Ä‘iá»‡n thoáº¡i Ä‘á»ƒ xem IR LED cÃ³ sÃ¡ng khi phÃ¡t khÃ´ng (camera tháº¥y Ä‘Æ°á»£c Ã¡nh sÃ¡ng há»“ng ngoáº¡i).

**4.2. Test IR Receiver**

DÃ¹ng remote báº¥t ká»³, áº¥n nÃºt vÃ  xem Serial Monitor cÃ³ log nháº­n tÃ­n hiá»‡u khÃ´ng:

```
[INFO] IR Received: Protocol=NEC, Value=0x20DF10EF
```

---

### 3.2. CÃ i Ä‘áº·t Backend Server

#### BÆ°á»›c 1: Clone source code

```bash
git clone https://github.com/your-repo/smartir-backend.git
cd smartir-backend
```

#### BÆ°á»›c 2: CÃ i Ä‘áº·t Python dependencies

```bash
# Táº¡o virtual environment (khuyáº¿n nghá»‹)
python -m venv venv

# KÃ­ch hoáº¡t virtual environment
# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

# CÃ i Ä‘áº·t packages
pip install -r requirements.txt
```

File `requirements.txt`:
```
Flask==2.3.0
paho-mqtt==1.6.1
python-dotenv==1.0.0
werkzeug==2.3.0
```

#### BÆ°á»›c 3: Cáº¥u hÃ¬nh mÃ´i trÆ°á»ng

Táº¡o file `.env`:

```env
# Database
DB_PATH=smartir.db

# MQTT
MQTT_HOST=your-broker.hivemq.cloud
MQTT_PORT=8883
MQTT_USER=your-mqtt-username
MQTT_PASS=YourPassword
MQTT_TLS_INSECURE=1

# Server
OFFLINE_SECS=30
SEED_SIMPLE_PRESETS=1
```

#### BÆ°á»›c 4: Khá»Ÿi táº¡o database

```bash
python -c "from demo_flask.app import init_db; init_db()"
```

Hoáº·c cháº¡y server má»™t láº§n (sáº½ tá»± Ä‘á»™ng khá»Ÿi táº¡o):

```bash
python demo_flask/app.py
```

#### BÆ°á»›c 5: Cháº¡y server

**Development mode:**

```bash
python demo_flask/app.py
```

Server cháº¡y táº¡i `http://0.0.0.0:5000`

**Production mode (vá»›i Gunicorn):**

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 demo_flask.app:app
```

#### BÆ°á»›c 6: Test API

```bash
# Test health check
curl http://localhost:5000/api/ir_hubs

# Káº¿t quáº£ mong Ä‘á»£i
{"items": [], "offline_secs": 30}
```

#### BÆ°á»›c 7: Deploy lÃªn server (tÃ¹y chá»n)

**Sá»­ dá»¥ng systemd (Linux):**

Táº¡o file `/etc/systemd/system/smartir.service`:

```ini
[Unit]
Description=SmartIR Backend Server
After=network.target

[Service]
Type=simple
User=yourusername
WorkingDirectory=/path/to/smartir-backend
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn -w 4 -b 0.0.0.0:5000 demo_flask.app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable vÃ  start service:

```bash
sudo systemctl enable smartir
sudo systemctl start smartir
sudo systemctl status smartir
```

---

### 3.3. CÃ i Ä‘áº·t Mobile App

#### BÆ°á»›c 1: Táº£i á»©ng dá»¥ng

**Android:**
1. Má»Ÿ Google Play Store
2. TÃ¬m kiáº¿m "SmartIR Control" (hoáº·c tÃªn app cá»§a báº¡n)
3. Nháº¥n "CÃ i Ä‘áº·t"

**iOS:**
1. Má»Ÿ App Store
2. TÃ¬m kiáº¿m "SmartIR Control"
3. Nháº¥n "Táº£i"

**Build tá»« source (cho developer):**

```bash
# Clone repo
git clone https://github.com/your-repo/smartir-app.git
cd smartir-app/App

# CÃ i Ä‘áº·t dependencies
flutter pub get

# Build & Run
flutter run

# Build APK (Android)
flutter build apk --release

# Build IPA (iOS)
flutter build ios --release
```

#### BÆ°á»›c 2: Cáº¥u hÃ¬nh káº¿t ná»‘i Server

Khi má»Ÿ app láº§n Ä‘áº§u:

1. Nháº­p **Server URL**: `http://your-server-ip:5000`
2. Nháº¥n "Káº¿t ná»‘i"
3. App sáº½ test connection vÃ  lÆ°u cáº¥u hÃ¬nh

**LÆ°u Ã½**: Náº¿u server cháº¡y trÃªn mÃ¡y local:
- Sá»­ dá»¥ng IP LAN (VD: `http://192.168.1.100:5000`)
- KhÃ´ng dÃ¹ng `localhost` vÃ¬ Ä‘iá»‡n thoáº¡i khÃ´ng thá»ƒ truy cáº­p

---

## 4. HÆ¯á»šNG DáºªN Sá»¬ Dá»¤NG

### 4.1. Thiáº¿t láº­p ban Ä‘áº§u

#### 4.1.1. QuÃ©t vÃ  thÃªm Hub

1. Má»Ÿ app, vÃ o tab **"Hub"**
2. Nháº¥n nÃºt **"QuÃ©t Hub"** (biá»ƒu tÆ°á»£ng ðŸ”)
3. App sáº½ quÃ©t vÃ  hiá»ƒn thá»‹ cÃ¡c Hub Ä‘ang online
4. Nháº¥n vÃ o Hub muá»‘n thÃªm
5. Äáº·t tÃªn cho Hub (VD: "Hub phÃ²ng khÃ¡ch")
6. Nháº¥n **"LÆ°u"**

**Kiá»ƒm tra tráº¡ng thÃ¡i Hub:**
- âœ… **Online**: Cháº¥m xanh, Hub Ä‘ang hoáº¡t Ä‘á»™ng
- âŒ **Offline**: Cháº¥m Ä‘á», Hub máº¥t káº¿t ná»‘i

### 4.2. ThÃªm thiáº¿t bá»‹

CÃ³ 2 cÃ¡ch thÃªm thiáº¿t bá»‹:

#### CÃ¡ch 1: Sá»­ dá»¥ng Preset cÃ³ sáºµn

**PhÃ¹ há»£p**: CÃ¡c thiáº¿t bá»‹ phá»• biáº¿n Ä‘Ã£ cÃ³ preset (Daikin, LG, Samsung, Panasonic...)

**CÃ¡c bÆ°á»›c:**

1. VÃ o tab **"Thiáº¿t bá»‹"**
2. Nháº¥n nÃºt **"+"** (ThÃªm thiáº¿t bá»‹)
3. Chá»n **"ThÃªm tá»« Preset"**
4. Chá»n:
   - **Loáº¡i thiáº¿t bá»‹**: AC, TV, hoáº·c Fan
   - **HÃ£ng**: Chá»n hÃ£ng thiáº¿t bá»‹ cá»§a báº¡n
   - **Model**: Chá»n model (náº¿u cÃ³)
5. Chá»n **Hub** Ä‘iá»u khiá»ƒn thiáº¿t bá»‹ nÃ y
6. Chá»n **PhÃ²ng** (VD: "PhÃ²ng khÃ¡ch", "PhÃ²ng ngá»§")
7. Äáº·t **TÃªn thiáº¿t bá»‹** (VD: "Äiá»u hÃ²a phÃ²ng ngá»§")
8. Nháº¥n **"LÆ°u"**

**Kiá»ƒm tra:**
- VÃ o thiáº¿t bá»‹ vá»«a táº¡o
- Thá»­ nháº¥n nÃºt **"Power"**
- Náº¿u thiáº¿t bá»‹ khÃ´ng pháº£n á»©ng â†’ Thá»­ preset khÃ¡c hoáº·c dÃ¹ng CÃ¡ch 2

#### CÃ¡ch 2: Thiáº¿t bá»‹ tÃ¹y chá»‰nh (Há»c lá»‡nh)

**PhÃ¹ há»£p**: Thiáº¿t bá»‹ khÃ´ng cÃ³ trong preset, hoáº·c preset khÃ´ng hoáº¡t Ä‘á»™ng

**CÃ¡c bÆ°á»›c:**

1. VÃ o tab **"Thiáº¿t bá»‹"**
2. Nháº¥n nÃºt **"+"**
3. Chá»n **"Thiáº¿t bá»‹ tÃ¹y chá»‰nh"**
4. Chá»n:
   - **Loáº¡i thiáº¿t bá»‹**: AC, TV, hoáº·c Fan
   - **Hub**: Hub Ä‘iá»u khiá»ƒn
   - **PhÃ²ng**: PhÃ²ng Ä‘áº·t thiáº¿t bá»‹
   - **TÃªn**: TÃªn thiáº¿t bá»‹
5. Nháº¥n **"Táº¡o"**
6. Thiáº¿t bá»‹ Ä‘Æ°á»£c táº¡o vá»›i cÃ¡c nÃºt trá»‘ng, cáº§n há»c tá»«ng nÃºt

**Há»c lá»‡nh cho tá»«ng nÃºt:**

Xem má»¥c [4.3. Há»c lá»‡nh IR](#43-há»c-lá»‡nh-ir)

### 4.3. Há»c lá»‡nh IR

#### Chuáº©n bá»‹:
- Remote váº­t lÃ½ cá»§a thiáº¿t bá»‹
- Hub ESP32 Ä‘Ã£ online
- Äáº·t remote cÃ¡ch Hub khoáº£ng 5-10cm, hÆ°á»›ng tháº³ng vÃ o IR Receiver

#### CÃ¡c bÆ°á»›c:

1. VÃ o thiáº¿t bá»‹ cáº§n há»c lá»‡nh
2. Nháº¥n vÃ o nÃºt muá»‘n há»c (VD: "Power")
3. Chá»n **"Há»c lá»‡nh"** (biá»ƒu tÆ°á»£ng ðŸŽ“)
4. MÃ n hÃ¬nh hiá»ƒn thá»‹: **"HÆ°á»›ng remote vÃ o Hub vÃ  áº¥n nÃºt..."**
5. áº¤n nÃºt tÆ°Æ¡ng á»©ng trÃªn remote váº­t lÃ½
6. Khi há»c thÃ nh cÃ´ng, mÃ n hÃ¬nh hiá»ƒn thá»‹:
   - âœ… **"Há»c thÃ nh cÃ´ng!"**
   - ThÃ´ng tin lá»‡nh: Protocol (VD: NEC), Value (VD: 0x20DF10EF)
7. Nháº¥n **"LÆ°u"**
8. Láº·p láº¡i cho cÃ¡c nÃºt khÃ¡c

**Tips:**
- Náº¿u há»c khÃ´ng thÃ nh cÃ´ng, thá»­ láº¡i vÃ  Ä‘áº£m báº£o:
  - Remote Ä‘á»§ pin
  - HÆ°á»›ng tháº³ng vÃ o IR Receiver
  - áº¤n nÃºt cháº¯c cháº¯n, giá»¯ khoáº£ng 1 giÃ¢y
- Má»™t sá»‘ remote AC phá»©c táº¡p cÃ³ thá»ƒ cáº§n há»c nhiá»u láº§n

### 4.4. Äiá»u khiá»ƒn thiáº¿t bá»‹

#### 4.4.1. Äiá»u khiá»ƒn thá»§ cÃ´ng

1. VÃ o tab **"Thiáº¿t bá»‹"**
2. Chá»n thiáº¿t bá»‹ muá»‘n Ä‘iá»u khiá»ƒn
3. Giao diá»‡n hiá»ƒn thá»‹ cÃ¡c nÃºt chá»©c nÄƒng theo loáº¡i thiáº¿t bá»‹:

**Äiá»u hÃ²a (AC):**
- ðŸ”´ **Power**: Báº­t/táº¯t
- ðŸŒ¡ï¸ **Temp +/-**: TÄƒng/giáº£m nhiá»‡t Ä‘á»™
- ðŸ”„ **Mode**: Cháº¿ Ä‘á»™ (Cool, Heat, Dry, Fan, Auto)
- ðŸ’¨ **Fan Speed**: Tá»‘c Ä‘á»™ quáº¡t
- ðŸŽ¯ **Swing**: HÆ°á»›ng giÃ³

**Tivi (TV):**
- ðŸ”´ **Power**: Báº­t/táº¯t
- ðŸ”‡ **Mute**: Táº¯t tiáº¿ng
- ðŸ”Š **Vol +/-**: Ã‚m lÆ°á»£ng
- ðŸ“º **CH +/-**: Chuyá»ƒn kÃªnh
- â¬†ï¸â¬‡ï¸â¬…ï¸âž¡ï¸ **Navigation**: Äiá»u hÆ°á»›ng
- âœ… **OK**: XÃ¡c nháº­n
- ðŸ  **Home**: Vá» trang chá»§
- â†©ï¸ **Back**: Quay láº¡i

**Quáº¡t (Fan):**
- ðŸ”´ **Power**: Báº­t/táº¯t
- ðŸ”„ **Mode**: Cháº¿ Ä‘á»™ (Normal, Natural, Sleep)
- ðŸ’¨ **Speed +/-**: Tá»‘c Ä‘á»™
- ðŸŒ€ **Swing**: Dao Ä‘á»™ng
- â° **Timer**: Háº¹n giá»

4. Nháº¥n nÃºt tÆ°Æ¡ng á»©ng
5. Hub sáº½ phÃ¡t tÃ­n hiá»‡u IR Ä‘áº¿n thiáº¿t bá»‹
6. App hiá»ƒn thá»‹ tráº¡ng thÃ¡i:
   - â³ **"Äang gá»­i..."**
   - âœ… **"ThÃ nh cÃ´ng"**
   - âŒ **"Tháº¥t báº¡i"** (náº¿u Hub offline hoáº·c lá»—i)

#### 4.4.2. Táº¡o Scene (Ká»‹ch báº£n)

**Chá»©c nÄƒng**: Gá»™p nhiá»u lá»‡nh thÃ nh má»™t ká»‹ch báº£n (VD: "Äi ngá»§" = Táº¯t TV + Báº­t AC 26Â°C + Táº¯t Ä‘Ã¨n)

**CÃ¡c bÆ°á»›c:**

1. VÃ o tab **"Scene"**
2. Nháº¥n **"+"** (Táº¡o scene má»›i)
3. Äáº·t tÃªn scene (VD: "Äi ngá»§", "Ra khá»i nhÃ ")
4. Chá»n biá»ƒu tÆ°á»£ng
5. ThÃªm cÃ¡c lá»‡nh:
   - Nháº¥n **"ThÃªm lá»‡nh"**
   - Chá»n thiáº¿t bá»‹
   - Chá»n nÃºt (VD: "Power Off")
   - Láº·p láº¡i cho cÃ¡c lá»‡nh khÃ¡c
6. Nháº¥n **"LÆ°u"**

**Cháº¡y scene:**
- VÃ o tab **"Scene"**
- Nháº¥n vÃ o scene muá»‘n cháº¡y
- App sáº½ thá»±c thi láº§n lÆ°á»£t cÃ¡c lá»‡nh

### 4.5. Quáº£n lÃ½ thiáº¿t bá»‹

#### 4.5.1. Chá»‰nh sá»­a thiáº¿t bá»‹

1. VÃ o tab **"Thiáº¿t bá»‹"**
2. Nháº¥n giá»¯ vÃ o thiáº¿t bá»‹ muá»‘n chá»‰nh sá»­a
3. Chá»n **"Chá»‰nh sá»­a"** (biá»ƒu tÆ°á»£ng âœï¸)
4. CÃ³ thá»ƒ thay Ä‘á»•i:
   - TÃªn thiáº¿t bá»‹
   - PhÃ²ng
   - Biá»ƒu tÆ°á»£ng
5. Nháº¥n **"LÆ°u"**

#### 4.5.2. XÃ³a thiáº¿t bá»‹

1. Nháº¥n giá»¯ vÃ o thiáº¿t bá»‹
2. Chá»n **"XÃ³a"** (biá»ƒu tÆ°á»£ng ðŸ—‘ï¸)
3. XÃ¡c nháº­n xÃ³a

**LÆ°u Ã½**: XÃ³a thiáº¿t bá»‹ sáº½ xÃ³a táº¥t cáº£ lá»‡nh Ä‘Ã£ há»c vÃ  cáº¥u hÃ¬nh liÃªn quan.

#### 4.5.3. TÃ¹y chá»‰nh Ã¡nh xáº¡ nÃºt

**Chá»©c nÄƒng**: Thay Ä‘á»•i nÃºt nÃ o thá»±c thi lá»‡nh nÃ o

**CÃ¡c bÆ°á»›c:**

1. VÃ o thiáº¿t bá»‹
2. Nháº¥n **"CÃ i Ä‘áº·t"** (âš™ï¸)
3. Chá»n **"Ãnh xáº¡ nÃºt"**
4. Chá»n nÃºt muá»‘n thay Ä‘á»•i (VD: "NÃºt 1")
5. Chá»n lá»‡nh tÆ°Æ¡ng á»©ng (VD: "power_command")
6. Nháº¥n **"LÆ°u"**

### 4.6. Cáº­p nháº­t Firmware (OTA)

**DÃ nh cho**: Admin/quáº£n trá»‹ viÃªn

#### 4.6.1. Upload firmware má»›i

1. VÃ o tab **"CÃ i Ä‘áº·t"**
2. Chá»n **"OTA Management"**
3. Nháº¥n **"Upload Firmware"**
4. Chá»n file `.bin` tá»« mÃ¡y tÃ­nh
5. Nháº­p version (VD: "1.2.0")
6. Nháº¥n **"Upload"**
7. Äá»£i upload hoÃ n táº¥t

#### 4.6.2. KÃ­ch hoáº¡t OTA cho Hub

1. VÃ o tab **"Hub"**
2. Chá»n Hub muá»‘n cáº­p nháº­t
3. Nháº¥n **"â‹®"** (menu)
4. Chá»n **"Cáº­p nháº­t Firmware"**
5. Chá»n version muá»‘n cáº­p nháº­t
6. XÃ¡c nháº­n

**QuÃ¡ trÃ¬nh OTA:**
- Hub táº£i firmware tá»« server
- Ghi vÃ o Flash
- Tá»± Ä‘á»™ng khá»Ÿi Ä‘á»™ng láº¡i
- Sau khoáº£ng 1-2 phÃºt, Hub sáº½ online trá»Ÿ láº¡i vá»›i version má»›i

**LÆ°u Ã½**: 
- KhÃ´ng ngáº¯t nguá»“n Hub trong khi OTA
- Äáº£m báº£o WiFi á»•n Ä‘á»‹nh

### 4.7. Sao lÆ°u & KhÃ´i phá»¥c

#### 4.7.1. Sao lÆ°u dá»¯ liá»‡u

**TrÃªn server:**

```bash
# Backup database
cp smartir.db smartir_backup_$(date +%Y%m%d).db

# Backup firmware files
tar -czf firmware_backup_$(date +%Y%m%d).tar.gz firmware_files/
```

#### 4.7.2. KhÃ´i phá»¥c dá»¯ liá»‡u

```bash
# Restore database
cp smartir_backup_20260128.db smartir.db

# Restore firmware files
tar -xzf firmware_backup_20260128.tar.gz
```

---

## 5. Xá»¬ LÃ Sá»° Cá»

### 5.1. Hub khÃ´ng káº¿t ná»‘i Ä‘Æ°á»£c WiFi

**Triá»‡u chá»©ng**: LED nhÃ¡y nhanh, khÃ´ng káº¿t ná»‘i Ä‘Æ°á»£c server

**NguyÃªn nhÃ¢n & Giáº£i phÃ¡p:**

1. **Sai tÃªn WiFi hoáº·c máº­t kháº©u**
   - Kiá»ƒm tra láº¡i `WIFI_SSID` vÃ  `WIFI_PASSWORD` trong `config.h`
   - Äáº£m báº£o khÃ´ng cÃ³ kÃ½ tá»± Ä‘áº·c biá»‡t gÃ¢y lá»—i
   - Re-upload firmware

2. **WiFi 5GHz**
   - ESP32 chá»‰ há»— trá»£ WiFi 2.4GHz
   - Äáº£m báº£o router phÃ¡t sÃ³ng 2.4GHz
   - Hoáº·c táº¡o má»™t máº¡ng 2.4GHz riÃªng

3. **TÃ­n hiá»‡u yáº¿u**
   - Äáº·t Hub gáº§n router hÆ¡n
   - Sá»­ dá»¥ng WiFi extender

4. **Router cháº·n thiáº¿t bá»‹**
   - Kiá»ƒm tra MAC filtering trÃªn router
   - Whitelist MAC address cá»§a ESP32

**CÃ¡ch reset WiFi:**

Nháº¥n giá»¯ nÃºt Reset trÃªn Hub 10 giÃ¢y, LED sáº½ nhÃ¡y Ä‘á»ƒ bÃ¡o hiá»‡u reset. Hub sáº½ vÃ o cháº¿ Ä‘á»™ cáº¥u hÃ¬nh WiFi.

### 5.2. Hub káº¿t ná»‘i WiFi nhÆ°ng khÃ´ng káº¿t ná»‘i MQTT

**Triá»‡u chá»©ng**: Hub cÃ³ IP, nhÆ°ng khÃ´ng giao tiáº¿p Ä‘Æ°á»£c vá»›i server

**NguyÃªn nhÃ¢n & Giáº£i phÃ¡p:**

1. **Sai thÃ´ng tin MQTT**
   - Kiá»ƒm tra `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`
   - Test káº¿t ná»‘i báº±ng MQTT client (VD: MQTT Explorer)

2. **Firewall cháº·n port 8883**
   - Kiá»ƒm tra firewall cá»§a router/server
   - Má»Ÿ port 8883 cho outbound connection

3. **Certificate lá»—i**
   - Náº¿u sá»­ dá»¥ng TLS/SSL, kiá»ƒm tra certificate
   - Thá»­ báº­t `MQTT_TLS_INSECURE=1` Ä‘á»ƒ test

4. **MQTT Broker offline**
   - Kiá»ƒm tra HiveMQ Cloud dashboard
   - Hoáº·c kiá»ƒm tra Mosquitto server Ä‘ang cháº¡y

### 5.3. Thiáº¿t bá»‹ khÃ´ng pháº£n á»©ng vá»›i lá»‡nh IR

**Triá»‡u chá»©ng**: áº¤n nÃºt trÃªn app nhÆ°ng thiáº¿t bá»‹ khÃ´ng pháº£n á»©ng

**NguyÃªn nhÃ¢n & Giáº£i phÃ¡p:**

1. **IR LED khÃ´ng hoáº¡t Ä‘á»™ng**
   - Kiá»ƒm tra káº¿t ná»‘i IR LED
   - DÃ¹ng camera Ä‘iá»‡n thoáº¡i xem LED cÃ³ sÃ¡ng khÃ´ng
   - Kiá»ƒm tra transistor vÃ  Ä‘iá»‡n trá»Ÿ
   - Thá»­ Ä‘á»•i IR LED má»›i

2. **Khoáº£ng cÃ¡ch quÃ¡ xa**
   - Äáº·t Hub gáº§n thiáº¿t bá»‹ hÆ¡n (< 5m)
   - Äáº£m báº£o khÃ´ng cÃ³ váº­t cáº£n

3. **Sai lá»‡nh IR**
   - Lá»‡nh há»c bá»‹ sai â†’ Há»c láº¡i
   - Sai preset â†’ Chá»n preset khÃ¡c hoáº·c dÃ¹ng custom device

4. **Hub offline**
   - Kiá»ƒm tra Hub Ä‘ang online trong app
   - Khá»Ÿi Ä‘á»™ng láº¡i Hub

### 5.4. KhÃ´ng há»c Ä‘Æ°á»£c lá»‡nh IR

**Triá»‡u chá»©ng**: áº¤n nÃºt trÃªn remote nhÆ°ng Hub khÃ´ng nháº­n

**NguyÃªn nhÃ¢n & Giáº£i phÃ¡p:**

1. **IR Receiver khÃ´ng hoáº¡t Ä‘á»™ng**
   - Kiá»ƒm tra káº¿t ná»‘i IR Receiver
   - Kiá»ƒm tra nguá»“n 3.3V
   - Thá»­ Ä‘á»•i IR Receiver má»›i

2. **Remote háº¿t pin**
   - Thay pin remote
   - Thá»­ remote khÃ¡c

3. **Khoáº£ng cÃ¡ch quÃ¡ xa**
   - Äáº·t remote cÃ¡ch Hub 5-10cm
   - HÆ°á»›ng tháº³ng vÃ o IR Receiver

4. **áº¤n nÃºt khÃ´ng Ä‘á»§ lÃ¢u**
   - áº¤n vÃ  giá»¯ nÃºt khoáº£ng 1 giÃ¢y
   - Má»™t sá»‘ remote cáº§n giá»¯ lÃ¢u hÆ¡n

### 5.5. App khÃ´ng káº¿t ná»‘i Ä‘Æ°á»£c Server

**Triá»‡u chá»©ng**: Lá»—i "Cannot connect to server"

**NguyÃªn nhÃ¢n & Giáº£i phÃ¡p:**

1. **Sai URL server**
   - Kiá»ƒm tra láº¡i URL: `http://IP:5000`
   - KhÃ´ng dÃ¹ng `https` náº¿u server khÃ´ng cÃ³ SSL
   - KhÃ´ng dÃ¹ng `localhost` (dÃ¹ng IP LAN)

2. **Server offline**
   - Kiá»ƒm tra server Ä‘ang cháº¡y:
     ```bash
     ps aux | grep python
     # hoáº·c
     systemctl status smartir
     ```
   - Khá»Ÿi Ä‘á»™ng láº¡i server náº¿u cáº§n

3. **Firewall cháº·n port 5000**
   - Táº¡m thá»i táº¯t firewall Ä‘á»ƒ test
   - Má»Ÿ port 5000:
     ```bash
     # Linux (ufw)
     sudo ufw allow 5000
     
     # Windows
     # Control Panel â†’ Firewall â†’ Advanced settings â†’ Inbound Rules â†’ New Rule
     ```

4. **Äiá»‡n thoáº¡i khÃ´ng cÃ¹ng máº¡ng LAN**
   - Äáº£m báº£o Ä‘iá»‡n thoáº¡i káº¿t ná»‘i cÃ¹ng WiFi vá»›i server
   - Hoáº·c sá»­ dá»¥ng IP public + port forwarding

### 5.6. OTA Update tháº¥t báº¡i

**Triá»‡u chá»©ng**: Hub khÃ´ng cáº­p nháº­t Ä‘Æ°á»£c firmware

**NguyÃªn nhÃ¢n & Giáº£i phÃ¡p:**

1. **File firmware lá»—i**
   - Upload láº¡i file firmware
   - Äáº£m báº£o file `.bin` Ä‘Ãºng (build tá»« PlatformIO)

2. **MD5 khÃ´ng khá»›p**
   - Re-upload firmware
   - Server sáº½ tá»± Ä‘á»™ng tÃ­nh láº¡i MD5

3. **WiFi bá»‹ ngáº¯t**
   - Äáº£m báº£o WiFi á»•n Ä‘á»‹nh
   - Thá»­ láº¡i khi máº¡ng tá»‘t hÆ¡n

4. **KhÃ´ng Ä‘á»§ dung lÆ°á»£ng Flash**
   - ESP32 cáº§n Ã­t nháº¥t 2MB Flash cho OTA
   - Kiá»ƒm tra kÃ­ch thÆ°á»›c firmware (khÃ´ng quÃ¡ 1.5MB)

5. **Firmware khÃ´ng khá»Ÿi Ä‘á»™ng**
   - Firmware má»›i cÃ³ lá»—i
   - ESP32 sáº½ tá»± Ä‘á»™ng rollback vá» firmware cÅ©
   - Kiá»ƒm tra lá»—i trong code, sá»­a vÃ  build láº¡i

---

## 6. CÃ‚U Há»ŽI THÆ¯á»œNG Gáº¶P

### Q1: TÃ´i cÃ³ thá»ƒ Ä‘iá»u khiá»ƒn bao nhiÃªu thiáº¿t bá»‹ vá»›i má»™t Hub?

**A**: KhÃ´ng giá»›i háº¡n vá» máº·t lÃ½ thuyáº¿t, nhÆ°ng thá»±c táº¿ phá»¥ thuá»™c vÃ o:
- **Pháº¡m vi IR**: 5-8m, thiáº¿t bá»‹ trong pháº¡m vi má»›i Ä‘iá»u khiá»ƒn Ä‘Æ°á»£c
- **RAM cá»§a ESP32**: Má»—i thiáº¿t bá»‹ chiáº¿m khoáº£ng 1-2KB RAM, ESP32 cÃ³ 320KB RAM
- **Khuyáº¿n nghá»‹**: 5-10 thiáº¿t bá»‹/Hub Ä‘á»ƒ Ä‘áº£m báº£o hiá»‡u suáº¥t tá»‘t

### Q2: TÃ´i cÃ³ thá»ƒ Ä‘iá»u khiá»ƒn khi khÃ´ng cÃ³ Internet?

**A**: Hiá»‡n táº¡i **khÃ´ng**. Há»‡ thá»‘ng cáº§n Internet Ä‘á»ƒ:
- App káº¿t ná»‘i Server
- Server giao tiáº¿p MQTT Broker
- Hub nháº­n lá»‡nh tá»« MQTT

**TÆ°Æ¡ng lai**: Sáº½ phÃ¡t triá»ƒn cháº¿ Ä‘á»™ Local Control (ESP-NOW) Ä‘á»ƒ Ä‘iá»u khiá»ƒn khi máº¥t Internet.

### Q3: Hub cÃ³ tiÃªu tá»‘n Ä‘iá»‡n nhiá»u khÃ´ng?

**A**: Ráº¥t Ã­t:
- **Idle**: ~0.5W (100mA @ 5V)
- **Active**: ~1W (200mA @ 5V)
- **Chi phÃ­ Ä‘iá»‡n/thÃ¡ng**: ~0.36 kWh = ~500 VNÄ (vá»›i giÃ¡ 1.5k/kWh)

### Q4: TÃ´i cÃ³ thá»ƒ sá»­ dá»¥ng ESP32 thÆ°á»ng thay vÃ¬ ESP32-S3?

**A**: **CÃ³**, code tÆ°Æ¡ng thÃ­ch vá»›i cáº£ ESP32 vÃ  ESP32-S3. Chá»‰ cáº§n thay Ä‘á»•i board trong `platformio.ini`:

```ini
[env:esp32]
platform = espressif32
board = esp32dev
```

### Q5: LÃ m tháº¿ nÃ o Ä‘á»ƒ Ä‘iá»u khiá»ƒn tá»« xa (khÃ´ng cÃ¹ng máº¡ng LAN)?

**A**: CÃ³ 3 cÃ¡ch:

**CÃ¡ch 1: Port Forwarding**
- VÃ o router, forward port 5000 ra ngoÃ i Internet
- Truy cáº­p qua IP public: `http://public-ip:5000`
- **LÆ°u Ã½ báº£o máº­t**: NÃªn dÃ¹ng HTTPS + authentication

**CÃ¡ch 2: VPN**
- Táº¡o VPN server táº¡i nhÃ  (OpenVPN, WireGuard)
- Káº¿t ná»‘i VPN tá»« Ä‘iá»‡n thoáº¡i
- Truy cáº­p server qua IP LAN nhÆ° bÃ¬nh thÆ°á»ng

**CÃ¡ch 3: Cloud Hosting**
- Deploy server lÃªn cloud (AWS, GCP, Azure, DigitalOcean)
- Hub vÃ  App Ä‘á»u káº¿t ná»‘i Ä‘áº¿n cloud server

### Q6: TÃ´i cÃ³ thá»ƒ dÃ¹ng MQTT Broker riÃªng thay vÃ¬ HiveMQ Cloud?

**A**: **CÃ³**, cÃ i Ä‘áº·t Mosquitto:

**Linux:**
```bash
sudo apt install mosquitto mosquitto-clients
sudo systemctl start mosquitto
sudo systemctl enable mosquitto
```

**Cáº¥u hÃ¬nh TLS (tÃ¹y chá»n):**
```bash
sudo nano /etc/mosquitto/conf.d/default.conf
```

```conf
listener 8883
cafile /etc/mosquitto/certs/ca.crt
certfile /etc/mosquitto/certs/server.crt
keyfile /etc/mosquitto/certs/server.key
require_certificate false
```

**Cáº­p nháº­t config trong firmware vÃ  server:**
- `MQTT_HOST`: IP cá»§a server Mosquitto
- `MQTT_PORT`: 1883 (no TLS) hoáº·c 8883 (TLS)

### Q7: LÃ m sao Ä‘á»ƒ backup vÃ  restore dá»¯ liá»‡u?

**A**: Xem má»¥c [4.7. Sao lÆ°u & KhÃ´i phá»¥c](#47-sao-lÆ°u--khÃ´i-phá»¥c)

### Q8: Hub cá»§a tÃ´i bá»‹ treo, lÃ m tháº¿ nÃ o Ä‘á»ƒ reset?

**A**: 

**Software Reset:**
- Nháº¥n nÃºt Reset trÃªn Hub 1 láº§n (ngáº¯n)
- Hub sáº½ khá»Ÿi Ä‘á»™ng láº¡i

**Factory Reset:**
- Nháº¥n giá»¯ nÃºt Reset 10 giÃ¢y
- LED nhÃ¡y nhanh
- Hub xÃ³a cáº¥u hÃ¬nh WiFi vÃ  MQTT, trá»Ÿ vá» tráº¡ng thÃ¡i ban Ä‘áº§u

**Re-flash Firmware:**
- Náº¿u firmware bá»‹ lá»—i, náº¡p láº¡i firmware qua USB:
  ```bash
  pio run --target upload
  ```

### Q9: TÃ´i cÃ³ thá»ƒ tÃ­ch há»£p vá»›i Google Home / Alexa khÃ´ng?

**A**: **ChÆ°a cÃ³ sáºµn**, nhÆ°ng cÃ³ thá»ƒ phÃ¡t triá»ƒn:

**Google Home:**
- Sá»­ dá»¥ng Google Assistant SDK
- Táº¡o Smart Home Action
- Map lá»‡nh voice â†’ REST API

**Alexa:**
- Sá»­ dá»¥ng Alexa Skills Kit
- Táº¡o Custom Skill
- Map intent â†’ REST API

**IFTTT:**
- Táº¡o webhook trong server
- TÃ­ch há»£p IFTTT applet
- VD: "Alexa, trigger Ä‘i ngá»§" â†’ IFTTT â†’ Server â†’ Scene

### Q10: LÃ m tháº¿ nÃ o Ä‘á»ƒ thÃªm há»— trá»£ giao thá»©c IR má»›i?

**A**: ThÆ° viá»‡n IRremoteESP8266 há»— trá»£ ráº¥t nhiá»u giao thá»©c. Náº¿u giao thá»©c cá»§a báº¡n chÆ°a cÃ³:

1. **Há»c dÆ°á»›i dáº¡ng RAW data** (khuyáº¿n nghá»‹):
   - Há»‡ thá»‘ng tá»± Ä‘á»™ng lÆ°u raw timing data
   - PhÃ¡t láº¡i chÃ­nh xÃ¡c nhÆ° remote gá»‘c

2. **ThÃªm giao thá»©c má»›i vÃ o IRremoteESP8266**:
   - Fork repo: https://github.com/crankyoldgit/IRremoteESP8266
   - PhÃ¢n tÃ­ch protocol cá»§a thiáº¿t bá»‹
   - Implement encode/decode functions
   - Táº¡o Pull Request

---

## 7. LIÃŠN Há»† & Há»– TRá»¢

### 7.1. ThÃ´ng tin liÃªn há»‡

- **Email**: support@smartir.com
- **Website**: https://smartir.com
- **GitHub**: https://github.com/your-repo/smartir
- **Facebook**: https://facebook.com/smartir
- **Zalo**: 0123456789

### 7.2. BÃ¡o lá»—i (Bug Report)

Náº¿u gáº·p lá»—i, vui lÃ²ng táº¡o issue trÃªn GitHub vá»›i thÃ´ng tin:

1. **MÃ´ táº£ lá»—i**: Lá»—i gÃ¬ xáº£y ra?
2. **CÃ¡c bÆ°á»›c tÃ¡i hiá»‡n**: LÃ m tháº¿ nÃ o Ä‘á»ƒ tÃ¡i hiá»‡n lá»—i?
3. **Káº¿t quáº£ mong Ä‘á»£i**: Báº¡n mong Ä‘á»£i Ä‘iá»u gÃ¬ xáº£y ra?
4. **MÃ´i trÆ°á»ng**: 
   - PhiÃªn báº£n firmware
   - PhiÃªn báº£n app
   - Model smartphone
5. **Log**: Serial Monitor log (náº¿u cÃ³)
6. **Screenshot**: áº¢nh chá»¥p mÃ n hÃ¬nh (náº¿u liÃªn quan Ä‘áº¿n UI)

### 7.3. ÄÃ³ng gÃ³p (Contribution)

ChÃºng tÃ´i ráº¥t hoan nghÃªnh sá»± Ä‘Ã³ng gÃ³p tá»« cá»™ng Ä‘á»“ng!

**CÃ¡ch Ä‘Ã³ng gÃ³p:**

1. Fork repository
2. Táº¡o branch má»›i: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Táº¡o Pull Request

**CÃ¡c lÄ©nh vá»±c cáº§n Ä‘Ã³ng gÃ³p:**
- ðŸ› Sá»­a lá»—i
- âœ¨ TÃ­nh nÄƒng má»›i
- ðŸ“ Cáº£i thiá»‡n tÃ i liá»‡u
- ðŸŒ Dá»‹ch sang ngÃ´n ngá»¯ khÃ¡c
- ðŸ§ª Viáº¿t tests
- ðŸŽ¨ Cáº£i thiá»‡n UI/UX

---

## 8. GIáº¤Y PHÃ‰P & Báº¢N QUYá»€N

Dá»± Ã¡n nÃ y Ä‘Æ°á»£c phÃ¡t hÃ nh dÆ°á»›i giáº¥y phÃ©p **MIT License**.

```
MIT License

Copyright (c) 2026 SmartIR Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

**PhiÃªn báº£n tÃ i liá»‡u**: 1.0  
**NgÃ y cáº­p nháº­t**: 28/01/2026  
**TÃ¡c giáº£**: SmartIR Team

---

**Cáº£m Æ¡n báº¡n Ä‘Ã£ sá»­ dá»¥ng há»‡ thá»‘ng SmartIR! ðŸŽ‰**

## 9. VOICE DEMO (ESP32-S3)

### 9.1. Phan cung voice
- Mic I2S: BCLK=GPIO17, WS=GPIO18, DIN=GPIO8
- Loa MAX98357A: BCLK=GPIO47, WS=GPIO48, DOUT=GPIO21
- Voice LED: GPIO5

### 9.2. Build va nap firmware
```bash
cd Firmware
pio run
pio run -t upload
```

### 9.3. Upload file WAV vao SPIFFS
Thu muc `Firmware/data` can co 3 file:
- `bat.wav`
- `tat.wav`
- `nghe.wav`

Nap SPIFFS:
```bash
cd Firmware
pio run -t uploadfs
```

### 9.4. Kich ban demo
1. Noi `hey_milk_milk` -> firmware phat `nghe.wav`.
2. Noi `bat dieu hoa` -> firmware phat `bat.wav` va day command `demo.power` vao queue IR.
3. Noi `tat dieu hoa` -> firmware phat `tat.wav` va day command `demo.power` vao queue IR.

Nguong nhan dang: `0.6`, cooldown: `1500ms`.

