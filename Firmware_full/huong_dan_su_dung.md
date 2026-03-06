# HƯỚNG DẪN SỬ DỤNG HỆ THỐNG ĐIỀU KHIỂN HỒNG NGOẠI THÔNG MINH

## MỤC LỤC

1. [Giới thiệu hệ thống](#1-giới-thiệu-hệ-thống)
2. [Yêu cầu hệ thống](#2-yêu-cầu-hệ-thống)
3. [Hướng dẫn cài đặt](#3-hướng-dẫn-cài-đặt)
4. [Hướng dẫn sử dụng](#4-hướng-dẫn-sử-dụng)
5. [Xử lý sự cố](#5-xử-lý-sự-cố)
6. [Câu hỏi thường gặp](#6-câu-hỏi-thường-gặp)

---

## 1. GIỚI THIỆU HỆ THỐNG

### 1.1. Tổng quan

Hệ thống điều khiển hồng ngoại thông minh là giải pháp Smart Home cho phép bạn điều khiển các thiết bị gia dụng (điều hòa, tivi, quạt...) từ xa thông qua smartphone. Hệ thống sử dụng công nghệ truyền thông hồng ngoại (IR) kết hợp với kết nối Internet để mang lại trải nghiệm điều khiển tiện lợi, hiện đại.

### 1.2. Tính năng chính

✅ **Điều khiển từ xa**: Điều khiển thiết bị từ bất kỳ đâu có Internet  
✅ **Học lệnh thông minh**: Học lệnh từ remote vật lý hiện có  
✅ **Đa thiết bị**: Một Hub điều khiển nhiều thiết bị  
✅ **Preset sẵn có**: Hơn 16 hãng phổ biến với 3 loại thiết bị (AC, TV, Fan)  
✅ **Quản lý theo phòng**: Tổ chức thiết bị theo từng phòng  
✅ **Cập nhật từ xa**: OTA firmware update không cần can thiệp vật lý  
✅ **Giao diện thân thiện**: Ứng dụng mobile dễ sử dụng

### 1.3. Thành phần hệ thống

```
📱 Ứng dụng Mobile (Flutter)
        ↓ ↑
🖥️ Backend Server (Flask + SQLite)
        ↓ ↑
☁️ MQTT Broker (HiveMQ Cloud)
        ↓ ↑
🔌 ESP32 IR Hub (Phần cứng)
        ↓ ↑
📺 Thiết bị gia dụng (AC, TV, Fan...)
```

---

## 2. YÊU CẦU HỆ THỐNG

### 2.1. Phần cứng

#### ESP32 IR Hub
- **Vi điều khiển**: ESP32-S3 hoặc ESP32 (dual-core, WiFi)
- **IR LED**: LED phát hồng ngoại 940nm
- **IR Receiver**: TSOP4838 hoặc tương đương
- **Nguồn**: 5V/1A qua USB
- **LED trạng thái**: LED đơn sắc
- **Nút Reset**: Nút nhấn

#### Smartphone
- **iOS**: iPhone 6s trở lên, iOS 12+
- **Android**: Android 6.0 (API 23) trở lên
- **RAM**: Tối thiểu 2GB
- **Dung lượng**: 100MB trống

### 2.2. Phần mềm

- **Server**: 
  - Python 3.8+
  - Flask, Paho-MQTT, SQLite3
  - 512MB RAM, 5GB ổ cứng
  - Linux/Windows/macOS

- **Firmware**: 
  - PlatformIO
  - Arduino Framework
  - ESP32 Board Support

### 2.3. Mạng

- **WiFi**: 2.4GHz 802.11 b/g/n (ESP32 không hỗ trợ 5GHz)
- **Internet**: 1 Mbps upload/download
- **Router**: Port forwarding nếu remote access
- **MQTT Broker**: HiveMQ Cloud hoặc tự host (Mosquitto)

---

## 3. HƯỚNG DẪN CÀI ĐẶT

### 3.1. Cài đặt ESP32 IR Hub

#### Bước 1: Chuẩn bị phần cứng

**Danh sách linh kiện:**
- 1x ESP32-S3 DevKit
- 1x IR LED 940nm
- 1x IR Receiver TSOP4838
- 1x Transistor NPN (2N2222 hoặc BC547)
- 1x Điện trở 100Ω (cho IR LED)
- 1x Điện trở 10kΩ (cho transistor)
- 1x LED (trạng thái)
- 1x Điện trở 220Ω (cho LED trạng thái)
- 1x Nút nhấn
- Dây nối, breadboard hoặc PCB

**Sơ đồ kết nối:**

```
ESP32-S3           Linh kiện
───────────────────────────────
GPIO 12  ────────► Transistor Base (qua R 10kΩ)
                   Transistor Collector ────► IR LED Cathode
                   IR LED Anode ────► 5V (qua R 100Ω)
                   Transistor Emitter ────► GND

GPIO 14  ────────► IR Receiver OUT
                   IR Receiver VCC ────► 3.3V
                   IR Receiver GND ────► GND

GPIO 4   ────────► LED Anode (qua R 220Ω)
                   LED Cathode ────► GND

GPIO 16  ────────► Button (một đầu)
                   Button (đầu kia) ────► GND
                   GPIO 16 pull-up internal

GND      ────────► Common Ground
5V       ────────► 5V USB
3.3V     ────────► 3.3V regulated
```

#### Bước 2: Cài đặt môi trường phát triển

**2.1. Cài đặt PlatformIO**

- **VS Code**: Cài extension "PlatformIO IDE"
- **CLI**: 
  ```bash
  pip install platformio
  ```

**2.2. Clone source code**

```bash
git clone https://github.com/your-repo/smartir-firmware.git
cd smartir-firmware/Firmware
```

**2.3. Cấu hình WiFi & MQTT**

Tạo file `include/config.h`:

```cpp
#ifndef CONFIG_H
#define CONFIG_H

// WiFi Configuration
#define WIFI_SSID "TenWiFiCuaBan"
#define WIFI_PASSWORD "MatKhauWiFi"

// MQTT Configuration
#define MQTT_HOST "your-broker.hivemq.cloud"
#define MQTT_PORT 8883
#define MQTT_USER "esp32_01"
#define MQTT_PASS "YourPassword"
#define MQTT_CLIENT_ID "ir_hub_001"

// Device Configuration
#define DEVICE_ID "ir_hub_001"

#endif
```

#### Bước 3: Biên dịch và upload

**3.1. Kết nối ESP32 với máy tính qua USB**

**3.2. Chọn đúng cổng COM/Serial**

```bash
# Windows
pio device list

# Linux/macOS
ls /dev/tty*
```

**3.3. Build và upload**

```bash
cd Firmware
pio run --target upload
```

**3.4. Kiểm tra Serial Monitor**

```bash
pio device monitor
```

Bạn sẽ thấy log:
```
[INFO] Booting...
[INFO] Connecting to WiFi: TenWiFiCuaBan
[INFO] WiFi connected. IP: 192.168.1.100
[INFO] Connecting to MQTT...
[INFO] MQTT connected
[INFO] System RUNNING
```

#### Bước 4: Test IR

**4.1. Test IR Transmitter**

Dùng camera điện thoại để xem IR LED có sáng khi phát không (camera thấy được ánh sáng hồng ngoại).

**4.2. Test IR Receiver**

Dùng remote bất kỳ, ấn nút và xem Serial Monitor có log nhận tín hiệu không:

```
[INFO] IR Received: Protocol=NEC, Value=0x20DF10EF
```

---

### 3.2. Cài đặt Backend Server

#### Bước 1: Clone source code

```bash
git clone https://github.com/your-repo/smartir-backend.git
cd smartir-backend
```

#### Bước 2: Cài đặt Python dependencies

```bash
# Tạo virtual environment (khuyến nghị)
python -m venv venv

# Kích hoạt virtual environment
# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

# Cài đặt packages
pip install -r requirements.txt
```

File `requirements.txt`:
```
Flask==2.3.0
paho-mqtt==1.6.1
python-dotenv==1.0.0
werkzeug==2.3.0
```

#### Bước 3: Cấu hình môi trường

Tạo file `.env`:

```env
# Database
DB_PATH=smartir.db

# MQTT
MQTT_HOST=your-broker.hivemq.cloud
MQTT_PORT=8883
MQTT_USER=esp32_01
MQTT_PASS=YourPassword
MQTT_TLS_INSECURE=1

# Server
OFFLINE_SECS=30
SEED_SIMPLE_PRESETS=1
```

#### Bước 4: Khởi tạo database

```bash
python -c "from demo_flask.app import init_db; init_db()"
```

Hoặc chạy server một lần (sẽ tự động khởi tạo):

```bash
python demo_flask/app.py
```

#### Bước 5: Chạy server

**Development mode:**

```bash
python demo_flask/app.py
```

Server chạy tại `http://0.0.0.0:5000`

**Production mode (với Gunicorn):**

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 demo_flask.app:app
```

#### Bước 6: Test API

```bash
# Test health check
curl http://localhost:5000/api/ir_hubs

# Kết quả mong đợi
{"items": [], "offline_secs": 30}
```

#### Bước 7: Deploy lên server (tùy chọn)

**Sử dụng systemd (Linux):**

Tạo file `/etc/systemd/system/smartir.service`:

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

Enable và start service:

```bash
sudo systemctl enable smartir
sudo systemctl start smartir
sudo systemctl status smartir
```

---

### 3.3. Cài đặt Mobile App

#### Bước 1: Tải ứng dụng

**Android:**
1. Mở Google Play Store
2. Tìm kiếm "SmartIR Control" (hoặc tên app của bạn)
3. Nhấn "Cài đặt"

**iOS:**
1. Mở App Store
2. Tìm kiếm "SmartIR Control"
3. Nhấn "Tải"

**Build từ source (cho developer):**

```bash
# Clone repo
git clone https://github.com/your-repo/smartir-app.git
cd smartir-app/App

# Cài đặt dependencies
flutter pub get

# Build & Run
flutter run

# Build APK (Android)
flutter build apk --release

# Build IPA (iOS)
flutter build ios --release
```

#### Bước 2: Cấu hình kết nối Server

Khi mở app lần đầu:

1. Nhập **Server URL**: `http://your-server-ip:5000`
2. Nhấn "Kết nối"
3. App sẽ test connection và lưu cấu hình

**Lưu ý**: Nếu server chạy trên máy local:
- Sử dụng IP LAN (VD: `http://192.168.1.100:5000`)
- Không dùng `localhost` vì điện thoại không thể truy cập

---

## 4. HƯỚNG DẪN SỬ DỤNG

### 4.1. Thiết lập ban đầu

#### 4.1.1. Quét và thêm Hub

1. Mở app, vào tab **"Hub"**
2. Nhấn nút **"Quét Hub"** (biểu tượng 🔍)
3. App sẽ quét và hiển thị các Hub đang online
4. Nhấn vào Hub muốn thêm
5. Đặt tên cho Hub (VD: "Hub phòng khách")
6. Nhấn **"Lưu"**

**Kiểm tra trạng thái Hub:**
- ✅ **Online**: Chấm xanh, Hub đang hoạt động
- ❌ **Offline**: Chấm đỏ, Hub mất kết nối

### 4.2. Thêm thiết bị

Có 2 cách thêm thiết bị:

#### Cách 1: Sử dụng Preset có sẵn

**Phù hợp**: Các thiết bị phổ biến đã có preset (Daikin, LG, Samsung, Panasonic...)

**Các bước:**

1. Vào tab **"Thiết bị"**
2. Nhấn nút **"+"** (Thêm thiết bị)
3. Chọn **"Thêm từ Preset"**
4. Chọn:
   - **Loại thiết bị**: AC, TV, hoặc Fan
   - **Hãng**: Chọn hãng thiết bị của bạn
   - **Model**: Chọn model (nếu có)
5. Chọn **Hub** điều khiển thiết bị này
6. Chọn **Phòng** (VD: "Phòng khách", "Phòng ngủ")
7. Đặt **Tên thiết bị** (VD: "Điều hòa phòng ngủ")
8. Nhấn **"Lưu"**

**Kiểm tra:**
- Vào thiết bị vừa tạo
- Thử nhấn nút **"Power"**
- Nếu thiết bị không phản ứng → Thử preset khác hoặc dùng Cách 2

#### Cách 2: Thiết bị tùy chỉnh (Học lệnh)

**Phù hợp**: Thiết bị không có trong preset, hoặc preset không hoạt động

**Các bước:**

1. Vào tab **"Thiết bị"**
2. Nhấn nút **"+"**
3. Chọn **"Thiết bị tùy chỉnh"**
4. Chọn:
   - **Loại thiết bị**: AC, TV, hoặc Fan
   - **Hub**: Hub điều khiển
   - **Phòng**: Phòng đặt thiết bị
   - **Tên**: Tên thiết bị
5. Nhấn **"Tạo"**
6. Thiết bị được tạo với các nút trống, cần học từng nút

**Học lệnh cho từng nút:**

Xem mục [4.3. Học lệnh IR](#43-học-lệnh-ir)

### 4.3. Học lệnh IR

#### Chuẩn bị:
- Remote vật lý của thiết bị
- Hub ESP32 đã online
- Đặt remote cách Hub khoảng 5-10cm, hướng thẳng vào IR Receiver

#### Các bước:

1. Vào thiết bị cần học lệnh
2. Nhấn vào nút muốn học (VD: "Power")
3. Chọn **"Học lệnh"** (biểu tượng 🎓)
4. Màn hình hiển thị: **"Hướng remote vào Hub và ấn nút..."**
5. Ấn nút tương ứng trên remote vật lý
6. Khi học thành công, màn hình hiển thị:
   - ✅ **"Học thành công!"**
   - Thông tin lệnh: Protocol (VD: NEC), Value (VD: 0x20DF10EF)
7. Nhấn **"Lưu"**
8. Lặp lại cho các nút khác

**Tips:**
- Nếu học không thành công, thử lại và đảm bảo:
  - Remote đủ pin
  - Hướng thẳng vào IR Receiver
  - Ấn nút chắc chắn, giữ khoảng 1 giây
- Một số remote AC phức tạp có thể cần học nhiều lần

### 4.4. Điều khiển thiết bị

#### 4.4.1. Điều khiển thủ công

1. Vào tab **"Thiết bị"**
2. Chọn thiết bị muốn điều khiển
3. Giao diện hiển thị các nút chức năng theo loại thiết bị:

**Điều hòa (AC):**
- 🔴 **Power**: Bật/tắt
- 🌡️ **Temp +/-**: Tăng/giảm nhiệt độ
- 🔄 **Mode**: Chế độ (Cool, Heat, Dry, Fan, Auto)
- 💨 **Fan Speed**: Tốc độ quạt
- 🎯 **Swing**: Hướng gió

**Tivi (TV):**
- 🔴 **Power**: Bật/tắt
- 🔇 **Mute**: Tắt tiếng
- 🔊 **Vol +/-**: Âm lượng
- 📺 **CH +/-**: Chuyển kênh
- ⬆️⬇️⬅️➡️ **Navigation**: Điều hướng
- ✅ **OK**: Xác nhận
- 🏠 **Home**: Về trang chủ
- ↩️ **Back**: Quay lại

**Quạt (Fan):**
- 🔴 **Power**: Bật/tắt
- 🔄 **Mode**: Chế độ (Normal, Natural, Sleep)
- 💨 **Speed +/-**: Tốc độ
- 🌀 **Swing**: Dao động
- ⏰ **Timer**: Hẹn giờ

4. Nhấn nút tương ứng
5. Hub sẽ phát tín hiệu IR đến thiết bị
6. App hiển thị trạng thái:
   - ⏳ **"Đang gửi..."**
   - ✅ **"Thành công"**
   - ❌ **"Thất bại"** (nếu Hub offline hoặc lỗi)

#### 4.4.2. Tạo Scene (Kịch bản)

**Chức năng**: Gộp nhiều lệnh thành một kịch bản (VD: "Đi ngủ" = Tắt TV + Bật AC 26°C + Tắt đèn)

**Các bước:**

1. Vào tab **"Scene"**
2. Nhấn **"+"** (Tạo scene mới)
3. Đặt tên scene (VD: "Đi ngủ", "Ra khỏi nhà")
4. Chọn biểu tượng
5. Thêm các lệnh:
   - Nhấn **"Thêm lệnh"**
   - Chọn thiết bị
   - Chọn nút (VD: "Power Off")
   - Lặp lại cho các lệnh khác
6. Nhấn **"Lưu"**

**Chạy scene:**
- Vào tab **"Scene"**
- Nhấn vào scene muốn chạy
- App sẽ thực thi lần lượt các lệnh

### 4.5. Quản lý thiết bị

#### 4.5.1. Chỉnh sửa thiết bị

1. Vào tab **"Thiết bị"**
2. Nhấn giữ vào thiết bị muốn chỉnh sửa
3. Chọn **"Chỉnh sửa"** (biểu tượng ✏️)
4. Có thể thay đổi:
   - Tên thiết bị
   - Phòng
   - Biểu tượng
5. Nhấn **"Lưu"**

#### 4.5.2. Xóa thiết bị

1. Nhấn giữ vào thiết bị
2. Chọn **"Xóa"** (biểu tượng 🗑️)
3. Xác nhận xóa

**Lưu ý**: Xóa thiết bị sẽ xóa tất cả lệnh đã học và cấu hình liên quan.

#### 4.5.3. Tùy chỉnh ánh xạ nút

**Chức năng**: Thay đổi nút nào thực thi lệnh nào

**Các bước:**

1. Vào thiết bị
2. Nhấn **"Cài đặt"** (⚙️)
3. Chọn **"Ánh xạ nút"**
4. Chọn nút muốn thay đổi (VD: "Nút 1")
5. Chọn lệnh tương ứng (VD: "power_command")
6. Nhấn **"Lưu"**

### 4.6. Cập nhật Firmware (OTA)

**Dành cho**: Admin/quản trị viên

#### 4.6.1. Upload firmware mới

1. Vào tab **"Cài đặt"**
2. Chọn **"OTA Management"**
3. Nhấn **"Upload Firmware"**
4. Chọn file `.bin` từ máy tính
5. Nhập version (VD: "1.2.0")
6. Nhấn **"Upload"**
7. Đợi upload hoàn tất

#### 4.6.2. Kích hoạt OTA cho Hub

1. Vào tab **"Hub"**
2. Chọn Hub muốn cập nhật
3. Nhấn **"⋮"** (menu)
4. Chọn **"Cập nhật Firmware"**
5. Chọn version muốn cập nhật
6. Xác nhận

**Quá trình OTA:**
- Hub tải firmware từ server
- Ghi vào Flash
- Tự động khởi động lại
- Sau khoảng 1-2 phút, Hub sẽ online trở lại với version mới

**Lưu ý**: 
- Không ngắt nguồn Hub trong khi OTA
- Đảm bảo WiFi ổn định

### 4.7. Sao lưu & Khôi phục

#### 4.7.1. Sao lưu dữ liệu

**Trên server:**

```bash
# Backup database
cp smartir.db smartir_backup_$(date +%Y%m%d).db

# Backup firmware files
tar -czf firmware_backup_$(date +%Y%m%d).tar.gz firmware_files/
```

#### 4.7.2. Khôi phục dữ liệu

```bash
# Restore database
cp smartir_backup_20260128.db smartir.db

# Restore firmware files
tar -xzf firmware_backup_20260128.tar.gz
```

---

## 5. XỬ LÝ SỰ CỐ

### 5.1. Hub không kết nối được WiFi

**Triệu chứng**: LED nháy nhanh, không kết nối được server

**Nguyên nhân & Giải pháp:**

1. **Sai tên WiFi hoặc mật khẩu**
   - Kiểm tra lại `WIFI_SSID` và `WIFI_PASSWORD` trong `config.h`
   - Đảm bảo không có ký tự đặc biệt gây lỗi
   - Re-upload firmware

2. **WiFi 5GHz**
   - ESP32 chỉ hỗ trợ WiFi 2.4GHz
   - Đảm bảo router phát sóng 2.4GHz
   - Hoặc tạo một mạng 2.4GHz riêng

3. **Tín hiệu yếu**
   - Đặt Hub gần router hơn
   - Sử dụng WiFi extender

4. **Router chặn thiết bị**
   - Kiểm tra MAC filtering trên router
   - Whitelist MAC address của ESP32

**Cách reset WiFi:**

Nhấn giữ nút Reset trên Hub 10 giây, LED sẽ nháy để báo hiệu reset. Hub sẽ vào chế độ cấu hình WiFi.

### 5.2. Hub kết nối WiFi nhưng không kết nối MQTT

**Triệu chứng**: Hub có IP, nhưng không giao tiếp được với server

**Nguyên nhân & Giải pháp:**

1. **Sai thông tin MQTT**
   - Kiểm tra `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`
   - Test kết nối bằng MQTT client (VD: MQTT Explorer)

2. **Firewall chặn port 8883**
   - Kiểm tra firewall của router/server
   - Mở port 8883 cho outbound connection

3. **Certificate lỗi**
   - Nếu sử dụng TLS/SSL, kiểm tra certificate
   - Thử bật `MQTT_TLS_INSECURE=1` để test

4. **MQTT Broker offline**
   - Kiểm tra HiveMQ Cloud dashboard
   - Hoặc kiểm tra Mosquitto server đang chạy

### 5.3. Thiết bị không phản ứng với lệnh IR

**Triệu chứng**: Ấn nút trên app nhưng thiết bị không phản ứng

**Nguyên nhân & Giải pháp:**

1. **IR LED không hoạt động**
   - Kiểm tra kết nối IR LED
   - Dùng camera điện thoại xem LED có sáng không
   - Kiểm tra transistor và điện trở
   - Thử đổi IR LED mới

2. **Khoảng cách quá xa**
   - Đặt Hub gần thiết bị hơn (< 5m)
   - Đảm bảo không có vật cản

3. **Sai lệnh IR**
   - Lệnh học bị sai → Học lại
   - Sai preset → Chọn preset khác hoặc dùng custom device

4. **Hub offline**
   - Kiểm tra Hub đang online trong app
   - Khởi động lại Hub

### 5.4. Không học được lệnh IR

**Triệu chứng**: Ấn nút trên remote nhưng Hub không nhận

**Nguyên nhân & Giải pháp:**

1. **IR Receiver không hoạt động**
   - Kiểm tra kết nối IR Receiver
   - Kiểm tra nguồn 3.3V
   - Thử đổi IR Receiver mới

2. **Remote hết pin**
   - Thay pin remote
   - Thử remote khác

3. **Khoảng cách quá xa**
   - Đặt remote cách Hub 5-10cm
   - Hướng thẳng vào IR Receiver

4. **Ấn nút không đủ lâu**
   - Ấn và giữ nút khoảng 1 giây
   - Một số remote cần giữ lâu hơn

### 5.5. App không kết nối được Server

**Triệu chứng**: Lỗi "Cannot connect to server"

**Nguyên nhân & Giải pháp:**

1. **Sai URL server**
   - Kiểm tra lại URL: `http://IP:5000`
   - Không dùng `https` nếu server không có SSL
   - Không dùng `localhost` (dùng IP LAN)

2. **Server offline**
   - Kiểm tra server đang chạy:
     ```bash
     ps aux | grep python
     # hoặc
     systemctl status smartir
     ```
   - Khởi động lại server nếu cần

3. **Firewall chặn port 5000**
   - Tạm thời tắt firewall để test
   - Mở port 5000:
     ```bash
     # Linux (ufw)
     sudo ufw allow 5000
     
     # Windows
     # Control Panel → Firewall → Advanced settings → Inbound Rules → New Rule
     ```

4. **Điện thoại không cùng mạng LAN**
   - Đảm bảo điện thoại kết nối cùng WiFi với server
   - Hoặc sử dụng IP public + port forwarding

### 5.6. OTA Update thất bại

**Triệu chứng**: Hub không cập nhật được firmware

**Nguyên nhân & Giải pháp:**

1. **File firmware lỗi**
   - Upload lại file firmware
   - Đảm bảo file `.bin` đúng (build từ PlatformIO)

2. **MD5 không khớp**
   - Re-upload firmware
   - Server sẽ tự động tính lại MD5

3. **WiFi bị ngắt**
   - Đảm bảo WiFi ổn định
   - Thử lại khi mạng tốt hơn

4. **Không đủ dung lượng Flash**
   - ESP32 cần ít nhất 2MB Flash cho OTA
   - Kiểm tra kích thước firmware (không quá 1.5MB)

5. **Firmware không khởi động**
   - Firmware mới có lỗi
   - ESP32 sẽ tự động rollback về firmware cũ
   - Kiểm tra lỗi trong code, sửa và build lại

---

## 6. CÂU HỎI THƯỜNG GẶP

### Q1: Tôi có thể điều khiển bao nhiêu thiết bị với một Hub?

**A**: Không giới hạn về mặt lý thuyết, nhưng thực tế phụ thuộc vào:
- **Phạm vi IR**: 5-8m, thiết bị trong phạm vi mới điều khiển được
- **RAM của ESP32**: Mỗi thiết bị chiếm khoảng 1-2KB RAM, ESP32 có 320KB RAM
- **Khuyến nghị**: 5-10 thiết bị/Hub để đảm bảo hiệu suất tốt

### Q2: Tôi có thể điều khiển khi không có Internet?

**A**: Hiện tại **không**. Hệ thống cần Internet để:
- App kết nối Server
- Server giao tiếp MQTT Broker
- Hub nhận lệnh từ MQTT

**Tương lai**: Sẽ phát triển chế độ Local Control (ESP-NOW) để điều khiển khi mất Internet.

### Q3: Hub có tiêu tốn điện nhiều không?

**A**: Rất ít:
- **Idle**: ~0.5W (100mA @ 5V)
- **Active**: ~1W (200mA @ 5V)
- **Chi phí điện/tháng**: ~0.36 kWh = ~500 VNĐ (với giá 1.5k/kWh)

### Q4: Tôi có thể sử dụng ESP32 thường thay vì ESP32-S3?

**A**: **Có**, code tương thích với cả ESP32 và ESP32-S3. Chỉ cần thay đổi board trong `platformio.ini`:

```ini
[env:esp32]
platform = espressif32
board = esp32dev
```

### Q5: Làm thế nào để điều khiển từ xa (không cùng mạng LAN)?

**A**: Có 3 cách:

**Cách 1: Port Forwarding**
- Vào router, forward port 5000 ra ngoài Internet
- Truy cập qua IP public: `http://public-ip:5000`
- **Lưu ý bảo mật**: Nên dùng HTTPS + authentication

**Cách 2: VPN**
- Tạo VPN server tại nhà (OpenVPN, WireGuard)
- Kết nối VPN từ điện thoại
- Truy cập server qua IP LAN như bình thường

**Cách 3: Cloud Hosting**
- Deploy server lên cloud (AWS, GCP, Azure, DigitalOcean)
- Hub và App đều kết nối đến cloud server

### Q6: Tôi có thể dùng MQTT Broker riêng thay vì HiveMQ Cloud?

**A**: **Có**, cài đặt Mosquitto:

**Linux:**
```bash
sudo apt install mosquitto mosquitto-clients
sudo systemctl start mosquitto
sudo systemctl enable mosquitto
```

**Cấu hình TLS (tùy chọn):**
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

**Cập nhật config trong firmware và server:**
- `MQTT_HOST`: IP của server Mosquitto
- `MQTT_PORT`: 1883 (no TLS) hoặc 8883 (TLS)

### Q7: Làm sao để backup và restore dữ liệu?

**A**: Xem mục [4.7. Sao lưu & Khôi phục](#47-sao-lưu--khôi-phục)

### Q8: Hub của tôi bị treo, làm thế nào để reset?

**A**: 

**Software Reset:**
- Nhấn nút Reset trên Hub 1 lần (ngắn)
- Hub sẽ khởi động lại

**Factory Reset:**
- Nhấn giữ nút Reset 10 giây
- LED nháy nhanh
- Hub xóa cấu hình WiFi và MQTT, trở về trạng thái ban đầu

**Re-flash Firmware:**
- Nếu firmware bị lỗi, nạp lại firmware qua USB:
  ```bash
  pio run --target upload
  ```

### Q9: Tôi có thể tích hợp với Google Home / Alexa không?

**A**: **Chưa có sẵn**, nhưng có thể phát triển:

**Google Home:**
- Sử dụng Google Assistant SDK
- Tạo Smart Home Action
- Map lệnh voice → REST API

**Alexa:**
- Sử dụng Alexa Skills Kit
- Tạo Custom Skill
- Map intent → REST API

**IFTTT:**
- Tạo webhook trong server
- Tích hợp IFTTT applet
- VD: "Alexa, trigger đi ngủ" → IFTTT → Server → Scene

### Q10: Làm thế nào để thêm hỗ trợ giao thức IR mới?

**A**: Thư viện IRremoteESP8266 hỗ trợ rất nhiều giao thức. Nếu giao thức của bạn chưa có:

1. **Học dưới dạng RAW data** (khuyến nghị):
   - Hệ thống tự động lưu raw timing data
   - Phát lại chính xác như remote gốc

2. **Thêm giao thức mới vào IRremoteESP8266**:
   - Fork repo: https://github.com/crankyoldgit/IRremoteESP8266
   - Phân tích protocol của thiết bị
   - Implement encode/decode functions
   - Tạo Pull Request

---

## 7. LIÊN HỆ & HỖ TRỢ

### 7.1. Thông tin liên hệ

- **Email**: support@smartir.com
- **Website**: https://smartir.com
- **GitHub**: https://github.com/your-repo/smartir
- **Facebook**: https://facebook.com/smartir
- **Zalo**: 0123456789

### 7.2. Báo lỗi (Bug Report)

Nếu gặp lỗi, vui lòng tạo issue trên GitHub với thông tin:

1. **Mô tả lỗi**: Lỗi gì xảy ra?
2. **Các bước tái hiện**: Làm thế nào để tái hiện lỗi?
3. **Kết quả mong đợi**: Bạn mong đợi điều gì xảy ra?
4. **Môi trường**: 
   - Phiên bản firmware
   - Phiên bản app
   - Model smartphone
5. **Log**: Serial Monitor log (nếu có)
6. **Screenshot**: Ảnh chụp màn hình (nếu liên quan đến UI)

### 7.3. Đóng góp (Contribution)

Chúng tôi rất hoan nghênh sự đóng góp từ cộng đồng!

**Cách đóng góp:**

1. Fork repository
2. Tạo branch mới: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Tạo Pull Request

**Các lĩnh vực cần đóng góp:**
- 🐛 Sửa lỗi
- ✨ Tính năng mới
- 📝 Cải thiện tài liệu
- 🌍 Dịch sang ngôn ngữ khác
- 🧪 Viết tests
- 🎨 Cải thiện UI/UX

---

## 8. GIẤY PHÉP & BẢN QUYỀN

Dự án này được phát hành dưới giấy phép **MIT License**.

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

**Phiên bản tài liệu**: 1.0  
**Ngày cập nhật**: 28/01/2026  
**Tác giả**: SmartIR Team

---

**Cảm ơn bạn đã sử dụng hệ thống SmartIR! 🎉**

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
