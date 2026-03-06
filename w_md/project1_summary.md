# Báo cáo phân tích hệ thống Smart IR (Project1)

Tổng hợp kiến trúc, luồng dữ liệu, thiết kế UI và triển khai dựa trên toàn bộ tài liệu trong thư mục `Project1`.

## 1. Tổng quan kiến trúc
- Mô hình 3 tầng Client–Server–Device: Flutter App ↔ Flask Server ↔ Smart IR Hub (ESP32-S3).
- Kết nối chính: App dùng HTTP/REST tới Flask (port 5000); Flask dùng MQTT/TLS (HiveMQ, 8883) tới Hub; Hub phát/thu IR 38 kHz tới thiết bị.
- Kiến trúc phản ánh ESP-IDF + FreeRTOS: tách Application Services, FreeRTOS tasks, Arduino framework và lớp ngoại vi.

## 2. Thành phần chi tiết
### 2.1 Mobile App (Flutter)
- Màn hình: Home (danh sách Hub, trạng thái online/offline), Device Control (Quạt/AC/TV), IR Learning, OTA Manager.
- State management: Provider (HubsState, DevicesState, PresetsState).
- API Client: HTTP gọi Flask; có mini panel log MQTT & cấu hình broker/IP server.
- Luồng người dùng: Home → chọn Hub → Thêm thiết bị (preset hoặc học lệnh) → Điều khiển; hỗ trợ thêm Smart IR bằng quét MQTT hoặc nhập tay.

### 2.2 Backend Server (Flask + Python)
- REST API `/api/*` cho App; cầu nối MQTT Bridge tới ESP32; OTA Server lưu & phát firmware; SQLite lưu `ir_hubs`, `devices`, `presets`, `device_commands`...
- Demo implementation (folder `demo_flask`): cấu hình qua biến môi trường MQTT_HOST/PORT/USER/PASS; polling 2s từ App; hỗ trợ endpoints gửi lệnh, học lệnh, preset, devices (xem §7).
- Deployment bản AWS (folder `Host_flask_aws`): script `setup.sh`, service systemd `demo_flask.service`, reverse proxy nginx `demo_flask.conf`; mặc định AUTO_INIT_DB & AUTO_START_MQTT bật.

### 2.3 MQTT Broker
- HiveMQ Cloud, TLS port 8883. Topics chuẩn hóa theo `smartir/{hubId}/...`.

### 2.4 Smart IR Hub (ESP32-S3)
- Application Services: `MqttService`, `IrService`, `NetworkService`, `OtaService`, `ConfigManager`.
- FreeRTOS tasks: `NetTask`, `IrTxTask`, `IrLearnTask`, `OtaTask`, `SystemTask`, cùng Queue/Semaphore IPC.
- FSM: BOOTING → WIFI_CONFIG → MQTT_CONNECTING → RUNNING ↔ LEARNING; nhánh OTA_UPDATE khi nhận yêu cầu OTA.
- Ngoại vi: IR TX GPIO12, IR RX GPIO14, LED GPIO4, Reset Button (tài liệu nêu GPIO16; NetworkService sơ đồ nêu GPIO47 – cần thống nhất), WiFi 802.11, NVS flash.
- Arduino layer & thư viện: WiFi, PubSubClient, IRremoteESP8266, ArduinoJson, Preferences/NVS, HTTPClient, Update.
- Hardware: ESP32-S3, Flash 16 MB, PSRAM 8 MB.

## 3. Luồng dữ liệu chính
- Gửi lệnh IR: App POST `/api/send` → Flask publish `cmd/send` → ESP32 phát IR → ESP32 báo `tele/ack` → Flask → App poll `/api/ack`.
- Học lệnh IR: App POST `/api/learn_start` → `cmd/learn_start` → ESP32 thu IR → `tele/learn_result` → Flask → App poll `/api/learn_result`.
- OTA: App POST `/api/ota/start` → `cmd/ota {url, md5}` → ESP32 HTTP GET firmware từ OTA server → flash & reboot → `tele/ota_ack`.
- Heartbeat: ESP32 publish `tele/status` mỗi ~10 s; Flask cập nhật `last_seen`; App GET `/api/devices` để đánh giá online/offline.
- Polling chu kỳ 2 s (demo_flask) cho ACK/learn_result/commands.

## 4. Giao thức & MQTT topics
- HTTP/REST: App ↔ Flask, JSON, port 5000.
- MQTT/TLS: Flask ↔ ESP32, HiveMQ 8883.
- IR 38 kHz: Hỗ trợ NEC, Sony, Panasonic, Daikin, Gree, LG, Samsung...
- Topics chính:
  - Server → Device: `smartir/{hubId}/cmd/send`, `/cmd/send_raw`, `/cmd/learn_start`, `/cmd/learn_stop`, `/cmd/ota`.
  - Device → Server: `smartir/{hubId}/tele/ack`, `/tele/learn_result`, `/tele/status`, `/tele/ota_ack`.
  - Payload mẫu: `{commandKey, protocol, value, raw_data}`, ACK `{requestId, success, error}`.

## 5. CSDL & schema
- `ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload)`
- `devices(device_id, name, type, hub_id, preset_id, last_seen, origin)`
- `presets(id, type, brand/model, display_name, commands/raw_data)`
- `preset_commands(preset_id, button_key, protocol, value, raw_data_json)`
- `device_commands(device_id, command_key, protocol, value, raw_data_json)`
- `learn_result(device_id, command_key, payload, updated_at)`
- Demo DB phụ: bảng `ack` (ACK mới nhất), `learn_result` (kết quả học IR) cho mỗi device/commandKey.

## 6. Thiết kế UI & User flow (App)
- Home: danh sách Hub, trạng thái từ `last_seen`, nút thêm Smart IR, icon cấu hình IP Flask.
- Mini panel đáy: hiển thị MQTT broker/user/pass, log kết nối/subscribe/publish; có thể thu gọn.
- Hub Detail: thông tin hub, thiết bị thuộc hub, đổi tên/xóa hub, gỡ thiết bị, nút “Thêm thiết bị”.
- Thêm Smart IR: quét qua MQTT broker hoặc nhập tay hub_id/mqtt_topic.
- Thêm thiết bị:
  - Preset (có sẵn): chọn theo brand/model, tự gán commandKey; dùng ngay không học.
  - Custom (học lệnh): chọn loại (fan/ac/tv), tạo device, giao diện học lệnh; nút hiển thị trạng thái “Chưa gán”.
- Học lệnh: bấm nút → `learn_start` → nhận kết quả → lưu DB → cập nhật UI.
- Layout điều khiển:
  - Quạt: 6 nút (Nguồn, Chế độ, Tốc độ ±, Hẹn giờ, Chuyển, Thêm), icon quạt lớn, grid bo tròn.
  - Điều hòa: hiển thị nhiệt độ lớn; chế độ/Tốc độ/Hướng; thanh tăng/giảm nhiệt; nút phụ (Ngủ, Hẹn giờ, Hướng, Tốc độ, Thêm); Power/Xoay.
  - TV: Power, Mute, D-Pad + OK, Volume ±, Channel ±, Menu, Home, Back, Keyboard, Apps.

## 7. API demo_flask (REST ↔ MQTT bridge)
- Env vars: MQTT_HOST/PORT/USER/PASS, optional DB_PATH, MQTT_TLS_INSECURE, OFFLINE_SECS.
- Endpoints chính:
  - POST `/api/send` `{deviceId, commandKey}` (thêm protocol info nếu preset).
  - POST `/api/learn_start`, `/api/learn_stop`.
  - POST `/api/send_learned` gửi raw đã học.
  - GET `/api/ack`, `/api/learn_result`, `/api/commands`.
  - GET `/api/presets?type=&brand=`; GET `/api/presets/{id}`.
  - POST `/api/devices` (từ preset), POST `/api/devices/custom`.
  - POST `/api/send_button` `{deviceId, buttonKey}`.
  - GET `/api/devices` trả danh sách + online/offline.

## 8. NetworkService & WiFi reset (ESP32)
- Quy trình: lấy device_id từ ConfigManager → `WiFiManager::autoConnect("SmartIR_<ID>", "12345678")`; nếu fail thì `ESP.restart()`. Khi WiFi sẵn sàng, chuyển pointer cho MqttService.
- Vòng loop: kiểm tra nút reset; giữ 5 s → `resetSettings()` → reboot để khởi tạo lại onboarding.
- Lưu ý khác biệt chân reset: sơ đồ NetworkService dùng GPIO47; tài liệu kiến trúc dùng GPIO16 – cần kiểm tra phần cứng thực tế.

## 9. Triển khai Host_flask_aws
- Môi trường: EC2 Amazon Linux 2023; mở port 22 (SSH giới hạn IP), 80 (HTTP).
- Upload code: `scp -i <key> Host_flask_aws ec2-user@<IP>:/home/ec2-user/`.
- Cài đặt: chạy `setup.sh`; tạo service systemd `demo_flask.service` (chỉnh thông tin MQTT); bật/khởi động `systemctl enable --now demo_flask`.
- Reverse proxy: copy `demo_flask.conf` vào `/etc/nginx/conf.d/`, `nginx -t` rồi reload; nếu 502 do SELinux, bật `httpd_can_network_connect`.
- DB mặc định `/home/ec2-user/Host_flask_aws/smartir.db`; Gunicorn 1 worker (threads=4) để tránh nhân đôi MQTT.

## 10. Tài nguyên sơ đồ
- Mermaid: `architecture_mermaid.md` (tổng quan, sequence data flow, FSM, component ESP32).
- PlantUML: `architecture.puml` (toàn hệ thống) và `architecture_esp32.puml` (riêng Hub); render bằng `java -jar plantuml.jar <file>`.
- ASCII sơ đồ kiến trúc và FSM có sẵn trong `archi.md`.

## 11. Công nghệ sử dụng
- Mobile: Flutter (Dart), Provider state.
- Backend: Python Flask, paho-mqtt, SQLite, Gunicorn (AWS), Nginx reverse proxy.
- Firmware: C++/Arduino framework trên ESP32-S3; FreeRTOS; IRremoteESP8266; PubSubClient; WiFiManager; ArduinoJson; HTTPClient/Update.
- Hạ tầng: HiveMQ Cloud (MQTT/TLS), OTA qua HTTP.

## 12. Lưu ý & khuyến nghị
- Thống nhất chân reset WiFi (GPIO16 vs GPIO47) và cập nhật sơ đồ/phần cứng cho đồng nhất.
- Xem xét gộp schema `ack`/`learn_result` demo vào schema chính để tránh trùng lặp dữ liệu.
- Khi scale Flask (AWS), tách MQTT consumer thành service riêng hoặc dùng hàng đợi để tránh duplicate subscribe khi tăng worker.
- Bổ sung kiểm thử end-to-end: App ↔ Flask ↔ MQTT ↔ ESP32 cho các luồng send/learn/OTA/heartbeat.
