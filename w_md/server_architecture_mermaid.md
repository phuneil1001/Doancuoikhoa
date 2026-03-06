# Kiến trúc Server - Hệ thống Smart IR

## Mô tả Tổng quan

Server Flask đóng vai trò trung tâm điều phối giữa ứng dụng di động (Flutter), MQTT Broker (HiveMQ Cloud) và các thiết bị ESP32 Hub. Server cung cấp:

- **REST API**: Giao tiếp với ứng dụng di động qua HTTP/JSON
- **MQTT Client**: Giao tiếp với ESP32 Hub qua MQTT Broker
- **SQLite Database**: Lưu trữ thông tin hub, thiết bị, lệnh IR, preset
- **File Storage**: Quản lý file firmware cho tính năng OTA

## 1. Kiến trúc Tổng quan

```mermaid
graph TB
    APP[📱 Ứng dụng Flutter]
    
    subgraph SERVER["🖥️ Flask Server"]
        API[REST API]
        MQTT[MQTT Client]
        DB[(SQLite Database)]
        FILES[Firmware Files]
    end
    
    BROKER[☁️ MQTT Broker<br/>HiveMQ Cloud]
    ESP32[🔌 ESP32 IR Hubs]
    
    APP -->|HTTP/JSON| API
    API -->|Đọc/Ghi| DB
    API <-->|Pub/Sub| MQTT
    MQTT <-->|TLS:8883| BROKER
    BROKER <-->|MQTT| ESP32
    FILES -.->|HTTP OTA| ESP32
    
    style SERVER fill:#e1f5ff
    style APP fill:#fff3e0
    style BROKER fill:#f3e5f5
    style ESP32 fill:#e8f5e9
```

## 2. Cấu trúc Cơ sở dữ liệu (SQLite)

### Các Bảng Chính

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "điều khiển"
    devices ||--o{ device_commands : "chứa lệnh"
    devices ||--o{ device_button_map : "ánh xạ nút"
    devices ||..o{ fullstate_auto_map : "logic auto-map theo hub_id"
    devices }o--|| presets : "khởi tạo từ"
    
    ir_hubs {
        TEXT hub_id PK "ID Hub"
        TEXT name "Tên Hub"
        INTEGER last_seen "Lần online cuối"
        TEXT status_payload "Trạng thái JSON"
    }
    
    devices {
        TEXT device_id PK "ID Thiết bị"
        TEXT name "Tên thiết bị"
        TEXT type "Loại: ac/tv/fan"
        TEXT room "Phòng"
        TEXT hub_id FK "Hub điều khiển"
        INTEGER preset_id FK "Preset ban đầu"
    }
    
    presets {
        INTEGER id PK
        TEXT type "Loại thiết bị"
        TEXT brand "Hãng: LG, Samsung..."
        TEXT model "Model"
    }
    
    device_commands {
        INTEGER id PK
        TEXT device_id FK
        TEXT command_key "Tên lệnh"
        TEXT source "preset/learned"
        TEXT ir_format "protocol/raw"
        TEXT raw_data_json "Dữ liệu raw IR"
    }
    
    device_button_map {
        TEXT device_id PK,FK
        TEXT button_key PK "Nút UI"
        TEXT command_key FK "Lệnh tương ứng"
    }

    fullstate_auto_map {
        TEXT hub_id PK
        TEXT request_id PK
        TEXT map_type "ac/tv/fan..."
        TEXT command_key
        TEXT status
        INTEGER matched_preset_id
        INTEGER updated_at
    }
```

**Các bảng phụ**: `preset_commands`, `button_templates`, `ack`, `learn_result`, `learn_requests`

### Bảng Mới Theo Backend Hiện Tại (thêm bên dưới bảng cũ)

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "1 hub - nhiều device (hub_id)"
    ir_hubs ||..o{ fullstate_auto_map : "logic hub_id (nét đứt)"
    ir_hubs ||--o{ ack_history : "lịch sử ack"
    devices ||--o{ ack : "ack theo device"
    devices ||--o{ learn_result : "kết quả học lệnh"
    ir_hubs ||--o{ learn_requests : "yêu cầu học lệnh"
    button_templates }o..o{ devices : "logic theo type (nét đứt)"

    fullstate_auto_map {
        TEXT hub_id PK
        TEXT request_id PK
        TEXT map_type "ac/tv/fan..."
        TEXT command_key
        TEXT status
        INTEGER matched_preset_id
        TEXT detail_json "gộp payload/candidates/error"
        INTEGER updated_at
    }

    ack_history {
        TEXT hub_id PK
        TEXT request_id PK
        TEXT payload
        INTEGER updated_at
    }

    ack {
        TEXT device_id PK
        TEXT payload
        INTEGER updated_at
    }

    learn_result {
        TEXT device_id PK
        TEXT command_key PK
        TEXT payload
        INTEGER updated_at
    }

    learn_requests {
        TEXT hub_id PK
        TEXT command_key PK
        TEXT device_id
        TEXT request_id
        INTEGER updated_at
    }

    button_templates {
        TEXT type PK
        TEXT button_key PK
        TEXT label_vi
        TEXT grp
        INTEGER order_index
    }
```

*Ghi chú: `fullstate_auto_map` đã rút gọn để dễ nhìn; cột chi tiết xem schema đầy đủ trong `Backend/app.py`.*

### Cột Mới Trên Bảng Cũ (Backend hiện tại)

- Liên kết chính: `devices.hub_id` -> `ir_hubs.hub_id` (1-n)
- Liên kết logic UI: `devices.type` <-> `button_templates.type` (không FK vật lý)
- `ir_hubs`: thêm `mqtt_topic`, `added`
- `devices`: thêm `last_seen`, `status_payload`
- `presets`: thêm `display_name`, `layout_version`
- `preset_commands`: thêm `freq_khz`, `repeat`, `mode`, `temp`, `fan`, `extra_json`
- `device_commands`: thêm `freq_khz`, `repeat`, `mode`, `temp`, `fan`, `extra_json`, `updated_at`

## 3. MQTT Topics Architecture

```mermaid
graph LR
    subgraph SERVER["Flask Server"]
        FLASK[Flask App<br/>MQTT Client]
    end
    
    subgraph BROKER["MQTT Broker"]
        TOPICS[Topic Router]
    end
    
    subgraph HUBS["ESP32 Hubs"]
        HUB[Hub: esp32_01]
    end
    
    %% Subscribe - Server listens
    TOPICS -->|"smartir/+/tele/ack"| FLASK
    TOPICS -->|"smartir/+/tele/learn_result"| FLASK
    TOPICS -->|"smartir/+/tele/status"| FLASK
    
    %% Publish - Server sends
    FLASK -->|"smartir/{hub_id}/cmd/send"| TOPICS
    FLASK -->|"smartir/{hub_id}/cmd/send_raw"| TOPICS
    FLASK -->|"smartir/{hub_id}/cmd/learn_start"| TOPICS
    FLASK -->|"smartir/{hub_id}/cmd/learn_stop"| TOPICS
    FLASK -->|"smartir/{hub_id}/cmd/ota"| TOPICS
    
    %% Hub subscriptions
    TOPICS -->|"smartir/esp32_01/cmd/#"| HUB
    HUB -->|"smartir/esp32_01/tele/#"| TOPICS
```

### MQTT Message Payloads

```mermaid
graph TB
    subgraph "📤 Server Publish (Command Topics)"
        CMD_SEND["smartir/{hub_id}/cmd/send<br/>{<br/>  requestId: string,<br/>  commandKey: string,<br/>  ts: number,<br/>  protocol: string,<br/>  nbits: number,<br/>  value: string<br/>}"]
        
        CMD_RAW["smartir/{hub_id}/cmd/send_raw<br/>{<br/>  requestId: string,<br/>  commandKey: string,<br/>  ts: number,<br/>  raw_data: [int...]<br/>}"]
        
        CMD_LEARN["smartir/{hub_id}/cmd/learn_start<br/>{<br/>  requestId: string,<br/>  commandKey: string<br/>}"]
        
        CMD_STOP["smartir/{hub_id}/cmd/learn_stop<br/>{<br/>  requestId: string<br/>}"]
        
        CMD_OTA["smartir/{hub_id}/cmd/ota<br/>{<br/>  requestId: string,<br/>  url: string,<br/>  md5: string<br/>}"]
    end
    
    subgraph "📥 Server Subscribe (Telemetry Topics)"
        TELE_ACK["smartir/{hub_id}/tele/ack<br/>{<br/>  requestId: string,<br/>  status: string,<br/>  commandKey: string<br/>}"]
        
        TELE_LEARN["smartir/{hub_id}/tele/learn_result<br/>{<br/>  commandKey: string,<br/>  protocol: string,<br/>  bits: number,<br/>  value: string,<br/>  raw_data: [int...]<br/>}"]
        
        TELE_STATUS["smartir/{hub_id}/tele/status<br/>{<br/>  uptime: number,<br/>  freeHeap: number,<br/>  rssi: number,<br/>  version: string<br/>}"]
    end
```

## 4. Giao tiếp MQTT

### Topics được sử dụng

**📤 Server Publish (Gửi lệnh đến ESP32)**
- `smartir/{hub_id}/cmd/send` - Gửi lệnh IR (dạng protocol)
- `smartir/{hub_id}/cmd/send_raw` - Gửi lệnh IR (dạng raw data)
- `smartir/{hub_id}/cmd/learn_start` - Bắt đầu học lệnh IR
- `smartir/{hub_id}/cmd/learn_stop` - Dừng học lệnh IR
- `smartir/{hub_id}/cmd/ota` - Kích hoạt cập nhật firmware

**📥 Server Subscribe (Nhận dữ liệu từ ESP32)**
- `smartir/+/tele/ack` - Xác nhận thực thi lệnh
- `smartir/+/tele/learn_result` - Kết quả học lệnh IR
- `smartir/+/tele/status` - Trạng thái Hub (uptime, RAM, RSSI, version)

```mermaid
sequenceDiagram
    participant Server as Flask Server
    participant Broker as MQTT Broker
    participant Hub as ESP32 Hub
    
    Note over Server,Hub: Gửi lệnh IR
    Server->>Broker: Publish cmd/send
    Broker->>Hub: Forward command
    Hub->>Broker: Publish tele/ack
    Broker->>Server: Forward ack
    
    Note over Server,Hub: Học lệnh IR
    Server->>Broker: Publish cmd/learn_start
    Broker->>Hub: Start learning mode
    Hub->>Broker: Publish tele/learn_result
    Broker->>Server: Forward result P1["GET /api/presets"]
        P2["GET /api/presets/{id}"]
    end
    
    DEV --> DEV_EP
    HUB --> HUB_EP
    CMD --> CMD_EP
    LRN --> LRN_EP
    OTA --> OTA_EP
    PRE --> PRE_EP
```

## 4. Thiết kế API cho HTTP Server

| Đường dẫn API | Phương thức | Chức năng |
|---------------|-------------|-----------|
| `/api/ir_hubs` | GET | Lấy danh sách tất cả IR Hub |
| `/api/ir_hubs/scan` | GET | Quét và phát hiện Hub mới |
| `/api/ir_hubs` | POST | Tạo/đăng ký Hub mới |
| `/api/devices` | GET | Lấy danh sách thiết bị (filter theo hubId/deviceId) |
| `/api/devices` | POST | Tạo thiết bị mới từ preset |
| `/api/devices/custom` | POST | Tạo thiết bị tùy chỉnh (học toàn bộ lệnh) |
| `/api/devices/{device_id}` | PATCH | Cập nhật tên/phòng của thiết bị |
| `/api/devices/{device_id}` | DELETE | Xóa thiết bị và dữ liệu liên quan |
| `/api/devices/{device_id}/button_map` | GET | Lấy ánh xạ nút bấm của thiết bị |
| `/api/devices/{device_id}/button_map` | PUT | Cập nhật ánh xạ nút bấm |
| `/api/send` | POST | Gửi lệnh IR theo commandKey |
| `/api/send_button` | POST | Gửi lệnh IR theo buttonKey |
| `/api/send_learned` | POST | Gửi lệnh IR đã học (raw data) |
| `/api/ack` | GET | Lấy xác nhận thực thi lệnh từ Hub |
| `/api/commands` | GET | Lấy danh sách lệnh của thiết bị |
| `/api/learn_start` | POST | Bắt đầu học lệnh IR từ remote |
| `/api/learn_stop` | POST | Dừng chế độ học lệnh IR |
| `/api/learn_result` | GET | Lấy kết quả lệnh vừa học |
| `/api/presets` | GET | Lấy danh sách preset (filter theo type/brand) |
| `/api/presets/{preset_id}` | GET | Lấy chi tiết preset và danh sách lệnh |
| `/api/ota/upload` | POST | Upload file firmware lên server |
| `/api/ota/download/{filename}` | GET | Tải firmware theo tên file |
| `/api/ota/download/latest` | GET | Tải firmware phiên bản mới nhất |
| `/api/ota/list` | GET | Liệt kê các firmware có sẵn |
| `/api/ota/trigger/{device_id}` | POST | Kích hoạt OTA update cho Hub |
| `/api/ota/delete/{filename}` | DELETE | Xóa file firmware |

## 5. Luồng Đăng ký Thiết bị

```mermaid
sequenceDiagram
    participant App as Ứng dụng
    participant API as Flask API
    participant DB as SQLite DB
    
    App->>API: POST /api/devices<br/>{deviceId, type, presetId, hubId}
    API->>DB: Thêm Hub (nếu chưa có)
    API->>DB: Thêm Device
    
    alt Có Preset
        API->>DB: Lấy lệnh từ preset_commands
        loop Với mỗi lệnh
            API->>DB: Tạo device_commands
            API->>DB: Tạo device_button_map
        end
    end
    
    API-->>App: 200 OK
    API-->>App: 200 OK {topic, payload}
    deactivate API
    
    MQTT->>Hub: cmd/send or cmd/send_raw
    
    activate Hub
    Hub->>Hub: Prepare IR signal
    Hub->>Device: Transmit IR @ 38kHz
    Hub->>MQTT: Publish smartir/{hub_id}/tele/ack<br/>{requestId, status: "success"}
    deactivate Hub
    
    MQTT->>API: tele/ack
    APLuồng Học lệnh IR

```mermaid
sequenceDiagram
    participant App as Ứng dụng
    participant API as Flask API
    participant DB as Database
    participant MQTT as MQTT Broker
    participant Hub as ESP32 Hub
    participant Remote as Remote vật lý
    
    App->>API: POST /api/learn_start<br/>{deviceId, commandKey}
    API->>DB: Lưu learn_requests
    API->>MQTT: Publish cmd/learn_start
    MQTT->>Hub: Chuyển tiếp lệnh
    Hub->>Hub: Bật chế độ học IR
    
    Note over Hub,Remote: Người dùng ấn nút trên remote
    Remote-->>Hub: Tín hiệu IR (38kHz)
    Hub->>Hub: Giải mã & lưu raw data
    
    Hub->>MQTT: Publish tele/learn_result
    MQTT->>API: Chuyển tiếp kết quả
    API->>DB: Lưu vào device_commands<br/>và device_button_map
    
    App->>API: GET /api/learn_result
    APLuồng Gửi lệnh IR

```mermaid
sequenceDiagram
    participant App as Ứng dụng
    participant API as Flask API
    participant DB as Database
    participant MQTT as MQTT Broker
    participant Hub as ESP32 Hub
    participant Device as Thiết bị IR
    
    App->>API: POST /api/send_button<br/>{deviceId, buttonKey}
    API->>DB: Truy vấn hub_id và command
    
    alt Định dạng Raw
        API->>MQTT: cmd/send_raw + raw_data
    else Định dạng Protocol
        API->>MQTT: cmd/send + protocol params
    end
    
    MQTT->>Hub: Chuyển tiếp lệnh
    Hub->>Device: Phát tín hiệu IR @ 38kHz
    Hub->>MQTT: Publish tele/ack
    MQTT->>API: Xác nhận hoàn thành
    API->>DB: Lưu ack
    
    App->>API: GET /api/ack
    API-->>App: Trạng thái thành công Processing"]
        REST[REST API Handlers]
        MQTT_HANDLERS[MQTT Callbacks]
        DB_OPS[Database Operations]
        FILE_OPS[File Operations]
        BUSINESS[Business Logic]
    end
    
    subgraph STORAGE["Data Storage"]
        DB[(SQLite DB<br/>10 Tables)]
        FILES[Firmware Files<br/>.bin]
    end
    
    subgraph OUTPUT["Data Output"]
        RESPONSE[HTTP Response]
        MQTT_OUT[MQTT Publish]
        FILE_SERVE[File Download]
    end
    
    %%Luồng Cập nhật Firmware OTA

```mermaid
sequenceDiagram
    participant App as Ứng dụng Admin
    participant API as Flask API
    participant FS as File Storage
    participant MQTT as MQTT Broker
    participant Hub as ESP32 Hub
    
    rect rgb(255, 250, 205)
    Note over App,FS: Bước 1: Upload Firmware
    App->>API: POST /api/ota/upload<br/>{file, version}
    API->>FS: Lưu firmware_v1.2.0.bin
    API->>API: Tính MD5 hash
    API-->>App: OK {filename, md5, url}
    end
    Kiến trúc Server Components

```mermaid
graph TB
    subgraph FLASK["Flask Application"]
        ROUTES[Route Handlers<br/>Device/Hub/Command/Learn/OTA]
        MQTT[MQTT Layer<br/>Paho Client]
        DB[Database Layer<br/>SQLite Connection]
        FILES[File Management<br/>Upload/Download/MD5]
    end
    
    subgraph EXTERNAL["Dịch vụ Bên ngoài"]
        BROKER[(HiveMQ Cloud<br/>MQTT Broker)]
        SQLITE[(SQLite DB<br/>smartir.db)]
        DISK[File System<br/>firmware_files/]
    end
    
    ROUTES --> DB
    ROUTES --> MQTT
    ROUTES --> FILES
    MQTT <--> BROKER
    DB <--> SQLITE
    FILES <--> DISK
    
    style FLASK fill:#e1f5ff
    style EXTERNAL fill:#f3e5f5
```

## 10. Cấu hình Môi trường

| Biến môi trường | Giá trị mặc định | Mô tả |
|----------------|------------------|-------|
| `DB_PATH` | `smartir.db` | Đường dẫn file SQLite |
| `OFFLINE_SECS` | `30` | Thời gian coi thiết bị offline (giây) |
| `MQTT_HOST` | HiveMQ endpoint | Địa chỉ MQTT Broker |
| `MQTT_PORT` | `8883` | Cổng MQTT (TLS) |
| `MQTT_USER` | `esp32_01` | Username MQTT |
| `MQTT_PASS` | - | Password MQTT |
| `MQTT_TLS_INSECURE` | `1` | Cho phép TLS không xác thực cert |
| `SEED_SIMPLE_PRESETS` | `0` | Tự động seed preset demo |

## 11. Tóm tắt Luồng Dữ liệu

1. **Client → Server**: Gửi HTTP request đến REST API
2. **Server → Database**: Đọc/ghi thông tin thiết bị, lệnh IR
3. **Server → MQTT Broker**: Publish lệnh điều khiển
4. **MQTT Broker → ESP32**: Chuyển tiếp lệnh đến Hub
5. **ESP32 → MQTT Broker**: Gửi telemetry (ack, status, learn result)
6. **MQTT Broker → Server**: Nhận và xử lý telemetry
7. **Server → Database**: Lưu kết quả vào DB
8. **Client ← Server**: Trả về response JSON cho ứng dụng
