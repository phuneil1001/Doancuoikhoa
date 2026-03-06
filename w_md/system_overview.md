# Sơ đồ Tổng quan Hệ thống Smart IR

## Kiến trúc Đơn giản

```mermaid
graph LR
    A[📱 Mobile App<br/>Flutter] -->|HTTP/REST| B[🖥️ Flask Server<br/>Python]
    B -->|MQTT/TLS| C[☁️ MQTT Broker<br/>HiveMQ]
    C -->|WiFi| D[🔌 ESP32-S3<br/>Smart IR Hub]
    D -->|IR 38kHz| E[📺 Thiết bị<br/>TV/AC/Quạt]
    E -.->|Học lệnh IR| D
    
    style A fill:#e1f5ff,stroke:#0288D1,stroke-width:2px
    style B fill:#fff4e1,stroke:#F57C00,stroke-width:2px
    style C fill:#f0e1ff,stroke:#7B1FA2,stroke-width:2px
    style D fill:#e1ffe1,stroke:#388E3C,stroke-width:2px
    style E fill:#ffe1e1,stroke:#D32F2F,stroke-width:2px
```

### Luồng hoạt động:
1. **Mobile App** gửi lệnh điều khiển qua HTTP
2. **Flask Server** chuyển đổi và gửi qua MQTT
3. **MQTT Broker** chuyển tiếp đến ESP32
4. **ESP32** phát tín hiệu hồng ngoại
5. **Thiết bị** nhận và thực thi lệnh

---

## 1. Kiến trúc Chi tiết (3 Tầng)

```mermaid
graph TB
    subgraph "Client Layer - Mobile App"
        A[Flutter App<br/>iOS/Android]
        A1[Provider State Management]
        A2[HTTP/REST Client]
        A3[UI Screens<br/>Home/Control/Learning/OTA]
    end
    
    subgraph "Server Layer - Cloud Backend"
        B[Flask Server<br/>Python + Gunicorn]
        B1[REST API<br/>Port 5000]
        B2[MQTT Bridge]
        B3[SQLite Database]
        B4[OTA Firmware Server]
    end
    
    subgraph "MQTT Broker"
        C[HiveMQ Cloud<br/>TLS Port 8883]
    end
    
    subgraph "Device Layer - IoT Hub"
        D[ESP32-S3<br/>Smart IR Hub]
        D1[FreeRTOS Tasks]
        D2[IR Transmitter<br/>GPIO12]
        D3[IR Receiver<br/>GPIO14]
        D4[WiFi 802.11]
    end
    
    subgraph "Controlled Devices"
        E1[Quạt<br/>Fan]
        E2[Điều hòa<br/>Air Conditioner]
        E3[Tivi<br/>Television]
        E4[Thiết bị khác<br/>Other IR Devices]
    end
    
    A -->|HTTP/REST<br/>JSON| B1
    B1 --> B2
    B2 -->|MQTT/TLS<br/>Publish/Subscribe| C
    C -->|MQTT Topics<br/>smartir/{hubId}/*| D4
    D --> D1
    D1 --> D2
    D1 --> D3
    D2 -.->|IR 38kHz<br/>Commands| E1
    D2 -.->|IR 38kHz<br/>Commands| E2
    D2 -.->|IR 38kHz<br/>Commands| E3
    D2 -.->|IR 38kHz<br/>Commands| E4
    E1 -.->|IR Signal<br/>Learning| D3
    E2 -.->|IR Signal<br/>Learning| D3
    E3 -.->|IR Signal<br/>Learning| D3
    
    A1 --> A
    A2 --> A
    A3 --> A
    B3 --> B
    B4 --> B
    
    style A fill:#e1f5ff
    style B fill:#fff4e1
    style C fill:#f0e1ff
    style D fill:#e1ffe1
    style E1 fill:#ffe1e1
    style E2 fill:#ffe1e1
    style E3 fill:#ffe1e1
    style E4 fill:#ffe1e1
```

## 2. Luồng Dữ liệu Chi tiết

### 2.1 Gửi Lệnh IR (Send Command Flow)
```mermaid
sequenceDiagram
    participant App as Flutter App
    participant Flask as Flask Server
    participant MQTT as MQTT Broker<br/>(HiveMQ)
    participant ESP32 as ESP32-S3 Hub
    participant Device as IR Device<br/>(Fan/AC/TV)
    
    App->>Flask: POST /api/send<br/>{deviceId, commandKey}
    Flask->>Flask: Lookup preset/learned command
    Flask->>MQTT: Publish: smartir/{hubId}/cmd/send<br/>{protocol, value, raw_data}
    MQTT->>ESP32: Forward MQTT message
    ESP32->>ESP32: IrTxTask processes command
    ESP32->>Device: Transmit IR signal (38kHz)
    Device-->>Device: Execute command
    ESP32->>MQTT: Publish: smartir/{hubId}/tele/ack<br/>{requestId, success}
    MQTT->>Flask: Forward acknowledgment
    Flask->>Flask: Store ACK in database
    App->>Flask: GET /api/ack (polling every 2s)
    Flask-->>App: Return ACK status
```

### 2.2 Học Lệnh IR (IR Learning Flow)
```mermaid
sequenceDiagram
    participant App as Flutter App
    participant Flask as Flask Server
    participant MQTT as MQTT Broker
    participant ESP32 as ESP32-S3 Hub
    participant Remote as Remote Control
    
    App->>Flask: POST /api/learn_start<br/>{deviceId, commandKey}
    Flask->>MQTT: Publish: smartir/{hubId}/cmd/learn_start
    MQTT->>ESP32: Forward learn command
    ESP32->>ESP32: FSM: RUNNING → LEARNING<br/>Activate IrLearnTask
    Note over ESP32: Waiting for IR signal...
    Remote->>ESP32: Press button<br/>(IR signal 38kHz)
    ESP32->>ESP32: Decode IR signal<br/>(protocol, value, raw_data)
    ESP32->>MQTT: Publish: smartir/{hubId}/tele/learn_result<br/>{commandKey, protocol, value, raw}
    MQTT->>Flask: Forward learn result
    Flask->>Flask: Store in learn_result table
    App->>Flask: GET /api/learn_result (polling)
    Flask-->>App: Return learned command
    App->>Flask: POST /api/send_learned<br/>Save to device_commands
    ESP32->>ESP32: FSM: LEARNING → RUNNING
```

### 2.3 OTA Update Flow
```mermaid
sequenceDiagram
    participant App as Flutter App
    participant Flask as Flask Server<br/>(OTA Server)
    participant MQTT as MQTT Broker
    participant ESP32 as ESP32-S3 Hub
    
    App->>Flask: POST /api/ota/start<br/>{hubId, firmwareFile}
    Flask->>Flask: Store firmware<br/>Generate URL & MD5
    Flask->>MQTT: Publish: smartir/{hubId}/cmd/ota<br/>{url, md5, version}
    MQTT->>ESP32: Forward OTA command
    ESP32->>ESP32: FSM: RUNNING → OTA_UPDATE<br/>Start OtaTask
    ESP32->>Flask: HTTP GET firmware file
    Flask-->>ESP32: Stream firmware binary
    ESP32->>ESP32: Validate MD5 checksum
    ESP32->>ESP32: Flash new firmware
    ESP32->>MQTT: Publish: tele/ota_ack<br/>{status: "success"}
    MQTT->>Flask: Forward OTA result
    Flask->>Flask: Update hub status
    ESP32->>ESP32: Reboot to new firmware
    App->>Flask: GET /api/ota/status (polling)
    Flask-->>App: Return OTA progress
```

## 3. Kiến trúc ESP32-S3 Firmware

### 3.1 FreeRTOS Tasks và IPC
```
┌─────────────────────────────────────────────────────────────┐
│                        ESP32-S3 Firmware                     │
├─────────────────────────────────────────────────────────────┤
│                    Application Services                      │
│  ┌──────────┬──────────┬──────────┬──────────┬────────────┐ │
│  │  MQTT    │    IR    │ Network  │   OTA    │  Config    │ │
│  │ Service  │ Service  │ Service  │ Service  │  Manager   │ │
│  └──────────┴──────────┴──────────┴──────────┴────────────┘ │
├─────────────────────────────────────────────────────────────┤
│                        FreeRTOS Layer                        │
│  Core 0:                        Core 1:                      │
│  ┌──────────┐  ┌──────────┐   ┌──────────┐  ┌──────────┐  │
│  │  NetTask │  │ OtaTask  │   │ IrTxTask │  │IrLearnTsk│  │
│  │          │  │          │   │          │  │          │  │
│  └────┬─────┘  └────┬─────┘   └────┬─────┘  └────┬─────┘  │
│       │             │              │             │         │
│  ┌────┴──────────────┴──────────────┴─────────────┴─────┐  │
│  │              Queue & Semaphore (IPC)                  │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  SystemTask: FSM + LED Control + Heartbeat           │  │
│  └──────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                      Arduino Framework                       │
│  WiFi | PubSubClient | IRremoteESP8266 | ArduinoJson       │
│  HTTPClient | Update | Preferences/NVS                      │
├─────────────────────────────────────────────────────────────┤
│                      Hardware Layer                          │
│  GPIO12 (IR TX) | GPIO14 (IR RX) | GPIO4 (LED)             │
│  GPIO16 (Reset) | WiFi 802.11 | Flash 16MB | PSRAM 8MB     │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Máy Trạng Thái Hệ thống (FSM)
```mermaid
stateDiagram-v2
    [*] --> BOOTING
    BOOTING --> WIFI_CONFIG: Power On
    
    WIFI_CONFIG --> MQTT_CONNECTING: WiFi Connected
    WIFI_CONFIG --> WIFI_CONFIG: No Credentials<br/>Start SoftAP
    
    MQTT_CONNECTING --> RUNNING: MQTT Connected
    MQTT_CONNECTING --> WIFI_CONFIG: Connection Failed
    
    RUNNING --> LEARNING: Receive cmd/learn_start
    RUNNING --> OTA_UPDATE: Receive cmd/ota
    RUNNING --> RUNNING: Send IR Command<br/>Heartbeat Status
    
    LEARNING --> RUNNING: Learn Complete<br/>Send tele/learn_result
    LEARNING --> RUNNING: Learn Stop/Timeout
    
    OTA_UPDATE --> BOOTING: Update Complete<br/>Reboot
    OTA_UPDATE --> RUNNING: Update Failed
    
    note right of RUNNING
        Normal operation:
        - Process IR commands
        - Send heartbeat every 10s
        - Handle MQTT messages
    end note
    
    note right of LEARNING
        IR Learning mode:
        - Listen for IR signals
        - Decode protocol
        - Send result to server
    end note
```

## 4. Cơ sở Dữ liệu (Database Schema)

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "has many"
    devices ||--o{ device_commands : "has learned"
    presets ||--o{ preset_commands : "contains"
    presets ||--o{ devices : "used by"
    
    ir_hubs {
        string hub_id PK
        string name
        string mqtt_topic
        datetime last_seen
        json status_payload
    }
    
    devices {
        int device_id PK
        string name
        string type
        string hub_id FK
        int preset_id FK
        datetime last_seen
        string origin
    }
    
    presets {
        int id PK
        string type
        string brand
        string model
        string display_name
        json commands
    }
    
    preset_commands {
        int preset_id FK
        string button_key
        string protocol
        string value
        json raw_data_json
    }
    
    device_commands {
        int device_id FK
        string command_key
        string protocol
        string value
        json raw_data_json
        datetime created_at
    }
    
    learn_result {
        int device_id FK
        string command_key
        json payload
        datetime updated_at
    }
```

## 5. MQTT Topics Hierarchy

```
smartir/{hubId}/
├── cmd/                          # Server → Device (Commands)
│   ├── send                      # Send IR command
│   ├── send_raw                  # Send raw IR data
│   ├── learn_start               # Start learning mode
│   ├── learn_stop                # Stop learning mode
│   └── ota                       # OTA update command
│
└── tele/                         # Device → Server (Telemetry)
    ├── ack                       # Command acknowledgment
    ├── learn_result              # Learning result
    ├── status                    # Heartbeat status (every 10s)
    └── ota_ack                   # OTA update result
```

### Message Payloads

**cmd/send:**
```json
{
  "requestId": "uuid-string",
  "protocol": "NEC",
  "value": "0xFF00FF",
  "bits": 32,
  "raw_data": [9000, 4500, 560, ...]
}
```

**tele/ack:**
```json
{
  "requestId": "uuid-string",
  "success": true,
  "error": null,
  "timestamp": 1738089600
}
```

**tele/status (Heartbeat):**
```json
{
  "hub_id": "smartir_001",
  "uptime": 3600,
  "wifi_rssi": -45,
  "free_heap": 150000,
  "version": "1.0.0"
}
```

## 6. Flutter App Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Flutter Application                   │
├─────────────────────────────────────────────────────────┤
│  UI Layer (Screens)                                      │
│  ┌──────────┬──────────┬──────────┬──────────┬────────┐ │
│  │   Home   │   Hub    │  Device  │  Learn   │  OTA   │ │
│  │  Screen  │  Detail  │ Control  │  Screen  │ Screen │ │
│  └──────────┴──────────┴──────────┴──────────┴────────┘ │
├─────────────────────────────────────────────────────────┤
│  State Management (Provider)                             │
│  ┌──────────┬──────────┬──────────┬──────────────────┐  │
│  │  Hubs    │ Devices  │ Presets  │  MQTT Settings   │  │
│  │  State   │  State   │  State   │     State        │  │
│  └──────────┴──────────┴──────────┴──────────────────┘  │
├─────────────────────────────────────────────────────────┤
│  Business Logic Layer                                    │
│  ┌──────────┬──────────┬──────────┬──────────────────┐  │
│  │   API    │  Device  │    IR    │       OTA        │  │
│  │  Client  │ Manager  │  Service │     Service      │  │
│  └──────────┴──────────┴──────────┴──────────────────┘  │
├─────────────────────────────────────────────────────────┤
│  HTTP Client (REST API)                                  │
│  → Flask Server (Port 5000)                              │
└─────────────────────────────────────────────────────────┘
```

## 7. Deployment Architecture (AWS)

```mermaid
graph LR
    subgraph "Internet"
        U[Mobile Users]
    end
    
    subgraph "AWS Cloud - EC2 Instance"
        subgraph "Security Group"
            N[Nginx Reverse Proxy<br/>Port 80]
            G[Gunicorn<br/>Port 5000<br/>1 worker + 4 threads]
            F[Flask Application]
            D[(SQLite DB<br/>smartir.db)]
        end
        M[MQTT Client]
    end
    
    subgraph "HiveMQ Cloud"
        H[MQTT Broker<br/>TLS Port 8883]
    end
    
    subgraph "IoT Devices"
        E1[ESP32 Hub 1]
        E2[ESP32 Hub 2]
        E3[ESP32 Hub N]
    end
    
    U -->|HTTP| N
    N -->|Proxy Pass| G
    G --> F
    F --> D
    F --> M
    M <-->|MQTT/TLS| H
    H <--> E1
    H <--> E2
    H <--> E3
    
    style U fill:#e1f5ff
    style N fill:#fff4e1
    style G fill:#fff4e1
    style F fill:#fff4e1
    style M fill:#f0e1ff
    style H fill:#f0e1ff
    style E1 fill:#e1ffe1
    style E2 fill:#e1ffe1
    style E3 fill:#e1ffe1
```

## 8. IR Protocol Support

Hệ thống hỗ trợ các giao thức IR phổ biến:

| Category | Protocols |
|----------|-----------|
| **AC/Điều hòa** | Daikin, Gree, LG, Mitsubishi, Panasonic, Samsung, Hitachi, Fujitsu, Carrier, Toshiba |
| **TV/Tivi** | NEC, Sony, RC5, RC6, Samsung, LG, Panasonic |
| **Fan/Quạt** | NEC, Custom protocols |
| **Universal** | RAW (learning mode for any device) |

## 9. WiFi Configuration & Reset

```mermaid
flowchart TD
    A[Power On] --> B{Stored WiFi<br/>Credentials?}
    B -->|Yes| C[Connect to WiFi]
    B -->|No| D[Start SoftAP Mode<br/>SmartIR_xxxx]
    
    C -->|Success| E[Connect to MQTT]
    C -->|Failed| D
    
    D --> F[User Connects<br/>via Mobile]
    F --> G[Web Portal<br/>Enter WiFi Creds]
    G --> H[Save to NVS]
    H --> C
    
    E --> I[Normal Operation<br/>RUNNING State]
    
    I --> J{Reset Button<br/>Pressed 5s?}
    J -->|Yes| K[Clear NVS Config]
    K --> L[Reboot]
    L --> B
    J -->|No| I
    
    style A fill:#e1f5ff
    style D fill:#ffe1e1
    style I fill:#e1ffe1
```

## 10. Device Control UI Layouts

### Quạt (Fan)
```
┌─────────────────────────────────┐
│         🌀 FAN ICON            │
│                                 │
│  ┌────────┐  ┌────────┐        │
│  │ NGUỒN  │  │ CHẾ ĐỘ │        │
│  └────────┘  └────────┘        │
│                                 │
│  ┌────────┐  ┌────────┐        │
│  │ TỐC ĐỘ │  │ TỐC ĐỘ │        │
│  │   -    │  │   +    │        │
│  └────────┘  └────────┘        │
│                                 │
│  ┌────────┐  ┌────────┐        │
│  │ HẸN GIỜ│  │ CHUYỂN │        │
│  └────────┘  └────────┘        │
└─────────────────────────────────┘
```

### Điều hòa (Air Conditioner)
```
┌─────────────────────────────────┐
│        ❄️  25°C  ❄️            │
│   [Mode: Mát] [Fan: Auto]      │
│                                 │
│   [-]  ══════════  [+]         │
│        Temperature              │
│                                 │
│  🔘 TỰ ĐỘNG  🔘 MÁT  🔘 NÓNG  │
│  🔘 KHÔ      🔘 QUẠT           │
│                                 │
│  [NGỦ] [HẸN GIỜ] [HƯỚNG] [+]  │
│                                 │
│  [⚡ NGUỒN]      [🔄 XOAY]     │
└─────────────────────────────────┘
```

### Tivi (Television)
```
┌─────────────────────────────────┐
│  [⚡ PWR]          [🔇 MUTE]   │
│                                 │
│            [  ▲  ]              │
│      [ ◄ ]  [ OK ]  [ ► ]      │
│            [  ▼  ]              │
│                                 │
│    [VOL-] [CH-] [CH+] [VOL+]   │
│                                 │
│    [MENU] [HOME] [BACK]         │
│    [⌨️ INPUT] [📱 APPS]         │
└─────────────────────────────────┘
```

---

## Tổng kết

Hệ thống Smart IR là một giải pháp IoT hoàn chỉnh với:
- ✅ Mobile app Flutter đa nền tảng
- ✅ Backend Flask với MQTT bridge
- ✅ ESP32-S3 firmware với FreeRTOS
- ✅ Hỗ trợ học lệnh IR (learning mode)
- ✅ OTA firmware update
- ✅ Database quản lý hubs, devices, presets
- ✅ Triển khai trên AWS với Nginx + Gunicorn
- ✅ Giao thức MQTT/TLS bảo mật

**Version:** 1.0  
**Last Updated:** January 28, 2026
