# Kiến trúc Phần mềm Hệ thống Smart IR

## 1. Tổng quan Kiến trúc

Hệ thống Smart IR được thiết kế theo mô hình **3 tầng (Client - Server - Device)**, tương tự kiến trúc ESP-IDF + FreeRTOS trong ảnh tham chiếu.

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Mobile App    │────▶  Flask Server   │────▶│   Smart IR Hub  │
│    (Flutter)    │     │    (Python)     │     │   (ESP32-S3)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
       │                       │                       │
   HTTP/REST              MQTT/TLS               IR 38kHz
       │                       │                       │
       ▼                       ▼                       ▼
   Điều khiển            Trung chuyển            Phát/Thu IR
```

---

## 2. Chi tiết các Thành phần

### 2.1 Mobile Application (Flutter)
| Module | Chức năng |
|--------|-----------|
| **Home Screen** | Hiển thị danh sách Hub, trạng thái online/offline |
| **Device Control** | Giao diện điều khiển thiết bị (Quạt/AC/TV) |
| **IR Learning** | Học lệnh IR từ remote gốc |
| **OTA Manager** | Quản lý cập nhật firmware |
| **State Management** | Provider pattern (HubsState, DevicesState, PresetsState) |
| **API Client** | HTTP Client giao tiếp với Flask Server |

### 2.2 Backend Server (Flask + Python)

| Module | Chức năng |
|--------|-----------|
| **REST API** | Cung cấp endpoints `/api/*` cho App |
| **MQTT Bridge** | Trung chuyển lệnh App ↔ ESP32 qua MQTT |
| **OTA Server** | Lưu trữ và phân phối firmware updates |
| **SQLite Database** | Lưu ir_hubs, devices, presets, device_commands |

### 2.3 Smart IR Hub (ESP32-S3)

#### **Thiết kế Firmware (Embedded Software Modules)**

Firmware trên ESP32 được thiết kế theo kiến trúc mô-đun, trong đó mỗi module đảm nhiệm một chức năng xác định và phối hợp với các module khác thông qua các giao diện nội bộ. Cấu trúc này giúp hệ thống hoạt động ổn định, dễ mở rộng và thuận tiện cho việc bảo trì.

| Module | Chức năng |
|--------|-----------|
| **Wi-Fi & Provisioning** | SoftAP mode, nhận SSID/PW, lưu cấu hình, chuyển sang STA, tự reconnect |
| **Network Service** | HTTP/REST, MQTT Client (TLS), WebSocket (tùy chọn) |
| **IR Engine** | IR Send, IR Receive/Learn, chuẩn hoá dữ liệu mã IR, chống trùng/ghi đè |
| **Storage** | Lưu mã IR, cấu hình nút/scene tối thiểu (NVS/Flash) |
| **Device Management** | device_id, tên thiết bị, trạng thái mạng, reset cấu hình |
| **OTA & Diagnostics** | Cập nhật firmware, log và mã lỗi |

#### **Ứng dụng người dùng (Application Services)**
| Service | Chức năng |
|---------|-----------|
| **MqttService** | MQTT Client, xử lý cmd/send, cmd/learn_start |
| **IrService** | Phát/Thu tín hiệu IR (IRremoteESP8266) |
| **NetworkService** | WiFi Manager, cấu hình mạng |
| **OtaService** | HTTP OTA update từ Flask Server |
| **ConfigManager** | Lưu cấu hình vào NVS Flash |

#### **FreeRTOS**
| Component | Chức năng |
|-----------|-----------|
| **Scheduler** | Lập lịch multi-tasking |
| **NetTask** | Task xử lý WiFi + MQTT loop (Core 0) |
| **IrTxTask** | Task phát lệnh IR từ Queue (Core 1) |
| **IrLearnTask** | Task học lệnh IR (Core 1) |
| **OtaTask** | Task cập nhật firmware OTA (Core 0) |
| **SystemTask** | Task FSM + LED + Heartbeat (Core 0) |
| **Queue/Semaphore** | IPC giữa các task |

#### **Máy trạng thái (FSM)**
```
BOOTING → WIFI_CONFIG → MQTT_CONNECTING → RUNNING ⟷ LEARNING
                                              ↓
                                         OTA_UPDATE
```

#### **Ngoại vi (Peripherals)**
| Pin | Chức năng |
|-----|-----------|
| GPIO12 | IR TX (phát) |
| GPIO14 | IR RX (thu) |
| GPIO4 | LED Status |
| GPIO16 | Reset Button (WiFi config) |
| WiFi | 802.11 b/g/n |
| NVS | Flash storage |

---

## 3. Lưu đồ Thuật toán RTOS Tổng quan

### 3.1 Sơ đồ Khởi động Hệ thống (Boot Sequence)

```mermaid
flowchart TD
    START([🔌 Power On]) --> INIT[Khởi tạo Serial, GPIO, LED]
    INIT --> CONFIG[ConfigManager.begin<br/>Đọc cấu hình từ NVS]
    CONFIG --> QUEUE[Tạo cmdQueue<br/>xQueueCreate]
    QUEUE --> MUTEX[Tạo learnMutex<br/>xSemaphoreCreateMutex]
    MUTEX --> MQTT_INIT[MqttService.begin<br/>Thiết lập MQTT client]
    MQTT_INIT --> OTA_INIT[OtaService.begin<br/>Thiết lập OTA service]
    OTA_INIT --> IR_INIT[IRsend.begin<br/>Khởi tạo IR TX]
    IR_INIT --> WIFI_INIT[NetworkService.begin<br/>Kết nối WiFi]
    WIFI_INIT --> TASKS[Tạo FreeRTOS Tasks]
    
    TASKS --> T1[xTaskCreatePinnedToCore<br/>NetTask - Core 0]
    TASKS --> T2[xTaskCreatePinnedToCore<br/>IrTxTask - Core 1]
    TASKS --> T3[xTaskCreatePinnedToCore<br/>IrLearnTask - Core 1]
    TASKS --> T4[xTaskCreatePinnedToCore<br/>OtaTask - Core 0]
    TASKS --> T5[xTaskCreatePinnedToCore<br/>SystemTask - Core 0]
    
    T1 & T2 & T3 & T4 & T5 --> SCHEDULER([⚙️ FreeRTOS Scheduler<br/>vTaskStartScheduler])
```

### 3.2 Sơ đồ Task Chính (Main Task Loops)

> PlantUML (export PNG/SVG): see `firmware_rtos_flow.puml`.

```mermaid
flowchart TB
    subgraph NETTASK["🌐 NetTask (Core 0)"]
        N1[Loop Start] --> N2{WiFi<br/>Connected?}
        N2 -->|No| N3[NetworkService.loop<br/>Xử lý WiFi config]
        N2 -->|Yes| N4[MqttService.loop<br/>MQTT reconnect & process]
        N3 --> N5[vTaskDelay 50ms]
        N4 --> N5
        N5 --> N1
    end
    
    subgraph IRTXTASK["📡 IrTxTask (Core 1)"]
        I1[Chờ Queue] --> I2{xQueueReceive<br/>cmdQueue}
        I2 -->|Có lệnh| I3{Raw Data?}
        I3 -->|Yes| I4[irSend.sendRaw]
        I3 -->|No| I5[Dispatch theo Protocol<br/>NEC/Sony/Panasonic...]
        I4 --> I6[Gửi ACK qua MQTT]
        I5 --> I6
        I6 --> I1
    end
    
    subgraph IRLEARNTASK["📚 IrLearnTask (Core 1)"]
        L1[Loop Start] --> L2{learnState ==<br/>WAITING?}
        L2 -->|No| L3[vTaskDelay 100ms]
        L2 -->|Yes| L4[irRecv.decode]
        L4 --> L5{IR Signal<br/>Received?}
        L5 -->|No| L6{Timeout?}
        L6 -->|No| L4
        L6 -->|Yes| L7[Gửi timeout error]
        L5 -->|Yes| L8[Xử lý & lưu raw data]
        L8 --> L9[publishLearnResult]
        L7 --> L10[learnState = DISABLED]
        L9 --> L10
        L3 --> L1
        L10 --> L1
    end
    
    subgraph OTATASK["🔄 OtaTask (Core 0)"]
        O1[Loop Start] --> O2[otaService.loop]
        O2 --> O3{OTA Request<br/>Pending?}
        O3 -->|No| O4[vTaskDelay 500ms]
        O3 -->|Yes| O5[Download firmware<br/>via HTTP]
        O5 --> O6[Flash & Verify MD5]
        O6 --> O7{Success?}
        O7 -->|Yes| O8[ESP.restart]
        O7 -->|No| O9[Gửi error via MQTT]
        O4 --> O1
        O9 --> O1
    end
    
    subgraph SYSTEMTASK["🖥️ SystemTask (Core 0)"]
        S1[Loop Start] --> S2[Kiểm tra WiFi/MQTT status]
        S2 --> S3[Cập nhật FSM State]
        S3 --> S4[Điều khiển LED theo state]
        S4 --> S5{MQTT mất > 5 phút?}
        S5 -->|Yes| S6[ESP.restart]
        S5 -->|No| S7[publishStatus heartbeat]
        S7 --> S8[vTaskDelay 100ms]
        S8 --> S1
    end
```

### 3.3 Sơ đồ Giao tiếp Liên Task (Inter-Task Communication)

```mermaid
flowchart LR
    subgraph MQTT_RX["📥 MQTT Receive"]
        MR1[cmd/send] 
        MR2[cmd/learn_start]
        MR3[cmd/ota]
    end
    
    subgraph QUEUES["📬 IPC"]
        Q1[(cmdQueue<br/>Size: 10)]
        S1[/learnMutex/]
        S2[/otaMutex/]
    end
    
    subgraph TASKS["⚙️ Tasks"]
        T1[IrTxTask]
        T2[IrLearnTask]
        T3[OtaTask]
    end
    
    subgraph MQTT_TX["📤 MQTT Publish"]
        MT1[tele/ack]
        MT2[tele/learn_result]
        MT3[tele/ota_ack]
        MT4[tele/status]
    end
    
    MR1 -->|xQueueSend| Q1
    Q1 -->|xQueueReceive| T1
    T1 --> MT1
    
    MR2 -->|Set state| S1
    S1 -->|Check| T2
    T2 --> MT2
    
    MR3 -->|setOtaRequest| S2
    S2 -->|Check| T3
    T3 --> MT3
    
    T1 -.->|SystemTask| MT4
```

### 3.4 Sơ đồ FSM Chi tiết (State Machine)

```mermaid
stateDiagram-v2
    [*] --> BOOTING: Power On
    
    BOOTING --> WIFI_CONFIG: No saved WiFi
    BOOTING --> MQTT_CONNECTING: WiFi connected
    
    WIFI_CONFIG --> MQTT_CONNECTING: User config saved
    WIFI_CONFIG --> WIFI_CONFIG: Reset button pressed
    
    MQTT_CONNECTING --> RUNNING: MQTT connected
    MQTT_CONNECTING --> WIFI_CONFIG: Connection failed 5x
    MQTT_CONNECTING --> ERROR: Timeout > 5min
    
    RUNNING --> LEARNING: cmd/learn_start
    RUNNING --> OTA_UPDATE: cmd/ota
    RUNNING --> ERROR: MQTT lost > 5min
    
    LEARNING --> RUNNING: learn_result sent
    LEARNING --> RUNNING: Timeout 30s
    
    OTA_UPDATE --> [*]: Reboot after flash
    OTA_UPDATE --> RUNNING: OTA failed
    
    ERROR --> [*]: ESP.restart()
    
    note right of BOOTING
        LED: Nhấp nháy nhanh
    end note
    
    note right of WIFI_CONFIG
        LED: Nhấp nháy chậm
        AP Mode: SmartIR_XXXX
    end note
    
    note right of RUNNING
        LED: Sáng liên tục
        Heartbeat: 10s
    end note
    
    note right of LEARNING
        LED: Nhấp nháy rất nhanh
        Timeout: 30s
    end note
```

### 3.5 Sơ đồ FSM Tổng quan (Overview State Machine)

```mermaid
stateDiagram-v2
    direction TB
    
    [*] --> INIT
    
    state "🔧 KHỞI TẠO\n💡Nháy 100ms" as INIT
    state "📶 KẾT NỐI\n💡Nháy 500ms" as NETWORK
    state "✅ SẴN SÀNG\n💡Sáng" as READY
    state "⚡ HOẠT ĐỘNG\n💡Nháy 50ms" as ACTIVE
    state "❌ LỖI\n💡SOS" as ERROR
    
    INIT --> NETWORK: OK
    INIT --> ERROR: Fail
    NETWORK --> READY: Connected
    NETWORK --> ERROR: Timeout
    READY --> ACTIVE: Lệnh
    ACTIVE --> READY: Xong
    READY --> ERROR: Mất mạng
    ACTIVE --> ERROR: Lỗi
    ERROR --> [*]: Reboot
```

**Bảng Ánh xạ Trạng thái:**

| Tổng quan | Chi tiết | LED | Mô tả |
|-----------|----------|-----|-------|
| **KHỞI TẠO** | BOOTING | Nháy 100ms | Khởi tạo NVS, GPIO, IR |
| **KẾT NỐI** | WIFI_CONFIG, MQTT_CONNECTING | Nháy 500ms | WiFi + MQTT |
| **SẴN SÀNG** | RUNNING | Sáng | Chờ lệnh, heartbeat 10s |
| **HOẠT ĐỘNG** | LEARNING, OTA_UPDATE | Nháy 50ms | IR/OTA đang chạy |
| **LỖI** | ERROR | SOS | Cần khởi động lại |

**Luồng Chính:**

```
      ┌──────────┐
      │ KHỞI TẠO │
      │ 💡Nháy100│
      └────┬─────┘
           │OK
      ┌────▼─────┐
      │ KẾT NỐI  │
      │ 💡Nháy500│
      └────┬─────┘
           │Connected
      ┌────▼─────┐     ┌──────────┐
      │ SẴN SÀNG │◄───►│ HOẠT ĐỘNG│
      │  💡Sáng  │     │ 💡Nháy50 │
      └────┬─────┘     └────┬─────┘
           │Lỗi             │Lỗi
      ┌────▼────────────────▼─────┐
      │          LỖI              │
      │        💡SOS              │
      └───────────┬───────────────┘
                  ▼
             [Reboot]
```

---

## 4. Luồng Dữ liệu

### 4.1 Gửi lệnh IR (Send Command)
```
App → POST /api/send → Flask → MQTT /cmd/send → ESP32 → IR TX → Thiết bị
                                                    ↓
App ← GET /api/ack ← Flask ← MQTT /tele/ack ← ESP32
```

### 4.2 Học lệnh IR (Learn Command)
```
App → POST /api/learn_start → Flask → MQTT /cmd/learn_start → ESP32
                                                                  ↓
                                                          IR RX ← Remote
                                                                  ↓
App ← GET /api/learn_result ← Flask ← MQTT /tele/learn_result ← ESP32
```

### 4.3 Cập nhật OTA (OTA Update)
```
App → POST /api/ota/start → Flask → MQTT /cmd/ota → ESP32
                                ↓                            ↓
                          OTA Server ←──── HTTP GET ←──── OtaService
                                                             ↓
App ← GET /api/ota/status ← Flask ← MQTT /tele/ota_ack ← ESP32 (reboot)
```

### 4.4 Heartbeat (Online/Offline)
```
ESP32 → MQTT /tele/status (mỗi 10s) → Flask cập nhật last_seen → App GET /api/devices
```

---

## 5. Giao thức Sử dụng

| Giao thức | Kết nối | Mô tả |
|-----------|---------|-------|
| **HTTP/REST** | App ↔ Flask | JSON API, port 5000 |
| **MQTT/TLS** | Flask ↔ ESP32 | HiveMQ Cloud, port 8883 |
| **IR 38kHz** | ESP32 ↔ Thiết bị | NEC, Sony, Panasonic, Daikin, Gree... |
| **WiFi** | ESP32 ↔ Router | 802.11 b/g/n, WPA2 |

---

## 6. MQTT Topics

| Topic | Hướng | Payload |
|-------|-------|---------|
| `smartir/{hubId}/cmd/send` | Server → Device | `{commandKey, protocol, value, raw_data}` |
| `smartir/{hubId}/cmd/learn_start` | Server → Device | `{requestId, commandKey}` |
| `smartir/{hubId}/cmd/ota` | Server → Device | `{url, md5, requestId}` |
| `smartir/{hubId}/tele/ack` | Device → Server | `{requestId, success, error}` |
| `smartir/{hubId}/tele/learn_result` | Device → Server | `{requestId, commandKey, protocol, value, raw_data}` |
| `smartir/{hubId}/tele/status` | Device → Server | `{state, uptime, rssi}` |

---

## 7. Database Schema (SQLite)

```sql
-- Hub quản lý
ir_hubs (hub_id, name, mqtt_topic, last_seen, status_payload)

-- Thiết bị điều khiển
devices (device_id, name, type, hub_id, preset_id, last_seen)

-- Preset có sẵn
presets (id, type, brand, model, display_name)
preset_commands (preset_id, button_key, protocol, value, raw_data_json)

-- Lệnh đã học
device_commands (device_id, command_key, protocol, value, raw_data_json)
learn_result (device_id, command_key, payload, updated_at)
```

---

## 8. Công nghệ Sử dụng

| Layer | Công nghệ |
|-------|-----------|
| Mobile App | Flutter, Dart, Provider |
| Backend | Python, Flask, paho-mqtt, SQLite |
| Firmware | C++, Arduino Framework |
| RTOS | FreeRTOS (tasks, queues, semaphores) |
| IR Library | IRremoteESP8266 |
| MQTT Broker | HiveMQ Cloud (TLS) |
| Hardware | ESP32-S3 (16MB Flash, 8MB PSRAM) |

---

## 9. Sơ đồ Kiến trúc (PlantUML)

Xem file `architecture.puml` để render sơ đồ kiến trúc đầy đủ.

```bash
# Render bằng PlantUML
java -jar plantuml.jar architecture.puml
```

Hoặc sử dụng VS Code extension "PlantUML" để preview trực tiếp.
