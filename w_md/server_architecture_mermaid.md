# Kiáº¿n trÃºc Server - Há»‡ thá»‘ng Smart IR

## MÃ´ táº£ Tá»•ng quan

Server Flask Ä‘Ã³ng vai trÃ² trung tÃ¢m Ä‘iá»u phá»‘i giá»¯a á»©ng dá»¥ng di Ä‘á»™ng (Flutter), MQTT Broker (HiveMQ Cloud) vÃ  cÃ¡c thiáº¿t bá»‹ ESP32 Hub. Server cung cáº¥p:

- **REST API**: Giao tiáº¿p vá»›i á»©ng dá»¥ng di Ä‘á»™ng qua HTTP/JSON
- **MQTT Client**: Giao tiáº¿p vá»›i ESP32 Hub qua MQTT Broker
- **SQLite Database**: LÆ°u trá»¯ thÃ´ng tin hub, thiáº¿t bá»‹, lá»‡nh IR, preset
- **File Storage**: Quáº£n lÃ½ file firmware cho tÃ­nh nÄƒng OTA

## 1. Kiáº¿n trÃºc Tá»•ng quan

```mermaid
graph TB
    APP[ðŸ“± á»¨ng dá»¥ng Flutter]
    
    subgraph SERVER["ðŸ–¥ï¸ Flask Server"]
        API[REST API]
        MQTT[MQTT Client]
        DB[(SQLite Database)]
        FILES[Firmware Files]
    end
    
    BROKER[â˜ï¸ MQTT Broker<br/>HiveMQ Cloud]
    ESP32[ðŸ”Œ ESP32 IR Hubs]
    
    APP -->|HTTP/JSON| API
    API -->|Äá»c/Ghi| DB
    API <-->|Pub/Sub| MQTT
    MQTT <-->|TLS:8883| BROKER
    BROKER <-->|MQTT| ESP32
    FILES -.->|HTTP OTA| ESP32
    
    style SERVER fill:#e1f5ff
    style APP fill:#fff3e0
    style BROKER fill:#f3e5f5
    style ESP32 fill:#e8f5e9
```

## 2. Cáº¥u trÃºc CÆ¡ sá»Ÿ dá»¯ liá»‡u (SQLite)

### CÃ¡c Báº£ng ChÃ­nh

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "Ä‘iá»u khiá»ƒn"
    devices ||--o{ device_commands : "chá»©a lá»‡nh"
    devices ||--o{ device_button_map : "Ã¡nh xáº¡ nÃºt"
    devices ||..o{ fullstate_auto_map : "logic auto-map theo hub_id"
    devices }o--|| presets : "khá»Ÿi táº¡o tá»«"
    
    ir_hubs {
        TEXT hub_id PK "ID Hub"
        TEXT name "TÃªn Hub"
        INTEGER last_seen "Láº§n online cuá»‘i"
        TEXT status_payload "Tráº¡ng thÃ¡i JSON"
    }
    
    devices {
        TEXT device_id PK "ID Thiáº¿t bá»‹"
        TEXT name "TÃªn thiáº¿t bá»‹"
        TEXT type "Loáº¡i: ac/tv/fan"
        TEXT room "PhÃ²ng"
        TEXT hub_id FK "Hub Ä‘iá»u khiá»ƒn"
        INTEGER preset_id FK "Preset ban Ä‘áº§u"
    }
    
    presets {
        INTEGER id PK
        TEXT type "Loáº¡i thiáº¿t bá»‹"
        TEXT brand "HÃ£ng: LG, Samsung..."
        TEXT model "Model"
    }
    
    device_commands {
        INTEGER id PK
        TEXT device_id FK
        TEXT command_key "TÃªn lá»‡nh"
        TEXT source "preset/learned"
        TEXT ir_format "protocol/raw"
        TEXT raw_data_json "Dá»¯ liá»‡u raw IR"
    }
    
    device_button_map {
        TEXT device_id PK,FK
        TEXT button_key PK "NÃºt UI"
        TEXT command_key FK "Lá»‡nh tÆ°Æ¡ng á»©ng"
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

**CÃ¡c báº£ng phá»¥**: `preset_commands`, `button_templates`, `ack`, `learn_result`, `learn_requests`

### Báº£ng Má»›i Theo Backend Hiá»‡n Táº¡i (thÃªm bÃªn dÆ°á»›i báº£ng cÅ©)

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "1 hub - nhiá»u device (hub_id)"
    ir_hubs ||..o{ fullstate_auto_map : "logic hub_id (nÃ©t Ä‘á»©t)"
    ir_hubs ||--o{ ack_history : "lá»‹ch sá»­ ack"
    devices ||--o{ ack : "ack theo device"
    devices ||--o{ learn_result : "káº¿t quáº£ há»c lá»‡nh"
    ir_hubs ||--o{ learn_requests : "yÃªu cáº§u há»c lá»‡nh"
    button_templates }o..o{ devices : "logic theo type (nÃ©t Ä‘á»©t)"

    fullstate_auto_map {
        TEXT hub_id PK
        TEXT request_id PK
        TEXT map_type "ac/tv/fan..."
        TEXT command_key
        TEXT status
        INTEGER matched_preset_id
        TEXT detail_json "gá»™p payload/candidates/error"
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

*Ghi chÃº: `fullstate_auto_map` Ä‘Ã£ rÃºt gá»n Ä‘á»ƒ dá»… nhÃ¬n; cá»™t chi tiáº¿t xem schema Ä‘áº§y Ä‘á»§ trong `Backend/app.py`.*

### Cá»™t Má»›i TrÃªn Báº£ng CÅ© (Backend hiá»‡n táº¡i)

- LiÃªn káº¿t chÃ­nh: `devices.hub_id` -> `ir_hubs.hub_id` (1-n)
- LiÃªn káº¿t logic UI: `devices.type` <-> `button_templates.type` (khÃ´ng FK váº­t lÃ½)
- `ir_hubs`: thÃªm `mqtt_topic`, `added`
- `devices`: thÃªm `last_seen`, `status_payload`
- `presets`: thÃªm `display_name`, `layout_version`
- `preset_commands`: thÃªm `freq_khz`, `repeat`, `mode`, `temp`, `fan`, `extra_json`
- `device_commands`: thÃªm `freq_khz`, `repeat`, `mode`, `temp`, `fan`, `extra_json`, `updated_at`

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
        HUB[Hub: your-mqtt-username]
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
    TOPICS -->|"smartir/your-mqtt-username/cmd/#"| HUB
    HUB -->|"smartir/your-mqtt-username/tele/#"| TOPICS
```

### MQTT Message Payloads

```mermaid
graph TB
    subgraph "ðŸ“¤ Server Publish (Command Topics)"
        CMD_SEND["smartir/{hub_id}/cmd/send<br/>{<br/>  requestId: string,<br/>  commandKey: string,<br/>  ts: number,<br/>  protocol: string,<br/>  nbits: number,<br/>  value: string<br/>}"]
        
        CMD_RAW["smartir/{hub_id}/cmd/send_raw<br/>{<br/>  requestId: string,<br/>  commandKey: string,<br/>  ts: number,<br/>  raw_data: [int...]<br/>}"]
        
        CMD_LEARN["smartir/{hub_id}/cmd/learn_start<br/>{<br/>  requestId: string,<br/>  commandKey: string<br/>}"]
        
        CMD_STOP["smartir/{hub_id}/cmd/learn_stop<br/>{<br/>  requestId: string<br/>}"]
        
        CMD_OTA["smartir/{hub_id}/cmd/ota<br/>{<br/>  requestId: string,<br/>  url: string,<br/>  md5: string<br/>}"]
    end
    
    subgraph "ðŸ“¥ Server Subscribe (Telemetry Topics)"
        TELE_ACK["smartir/{hub_id}/tele/ack<br/>{<br/>  requestId: string,<br/>  status: string,<br/>  commandKey: string<br/>}"]
        
        TELE_LEARN["smartir/{hub_id}/tele/learn_result<br/>{<br/>  commandKey: string,<br/>  protocol: string,<br/>  bits: number,<br/>  value: string,<br/>  raw_data: [int...]<br/>}"]
        
        TELE_STATUS["smartir/{hub_id}/tele/status<br/>{<br/>  uptime: number,<br/>  freeHeap: number,<br/>  rssi: number,<br/>  version: string<br/>}"]
    end
```

## 4. Giao tiáº¿p MQTT

### Topics Ä‘Æ°á»£c sá»­ dá»¥ng

**ðŸ“¤ Server Publish (Gá»­i lá»‡nh Ä‘áº¿n ESP32)**
- `smartir/{hub_id}/cmd/send` - Gá»­i lá»‡nh IR (dáº¡ng protocol)
- `smartir/{hub_id}/cmd/send_raw` - Gá»­i lá»‡nh IR (dáº¡ng raw data)
- `smartir/{hub_id}/cmd/learn_start` - Báº¯t Ä‘áº§u há»c lá»‡nh IR
- `smartir/{hub_id}/cmd/learn_stop` - Dá»«ng há»c lá»‡nh IR
- `smartir/{hub_id}/cmd/ota` - KÃ­ch hoáº¡t cáº­p nháº­t firmware

**ðŸ“¥ Server Subscribe (Nháº­n dá»¯ liá»‡u tá»« ESP32)**
- `smartir/+/tele/ack` - XÃ¡c nháº­n thá»±c thi lá»‡nh
- `smartir/+/tele/learn_result` - Káº¿t quáº£ há»c lá»‡nh IR
- `smartir/+/tele/status` - Tráº¡ng thÃ¡i Hub (uptime, RAM, RSSI, version)

```mermaid
sequenceDiagram
    participant Server as Flask Server
    participant Broker as MQTT Broker
    participant Hub as ESP32 Hub
    
    Note over Server,Hub: Gá»­i lá»‡nh IR
    Server->>Broker: Publish cmd/send
    Broker->>Hub: Forward command
    Hub->>Broker: Publish tele/ack
    Broker->>Server: Forward ack
    
    Note over Server,Hub: Há»c lá»‡nh IR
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

## 4. Thiáº¿t káº¿ API cho HTTP Server

| ÄÆ°á»ng dáº«n API | PhÆ°Æ¡ng thá»©c | Chá»©c nÄƒng |
|---------------|-------------|-----------|
| `/api/ir_hubs` | GET | Láº¥y danh sÃ¡ch táº¥t cáº£ IR Hub |
| `/api/ir_hubs/scan` | GET | QuÃ©t vÃ  phÃ¡t hiá»‡n Hub má»›i |
| `/api/ir_hubs` | POST | Táº¡o/Ä‘Äƒng kÃ½ Hub má»›i |
| `/api/devices` | GET | Láº¥y danh sÃ¡ch thiáº¿t bá»‹ (filter theo hubId/deviceId) |
| `/api/devices` | POST | Táº¡o thiáº¿t bá»‹ má»›i tá»« preset |
| `/api/devices/custom` | POST | Táº¡o thiáº¿t bá»‹ tÃ¹y chá»‰nh (há»c toÃ n bá»™ lá»‡nh) |
| `/api/devices/{device_id}` | PATCH | Cáº­p nháº­t tÃªn/phÃ²ng cá»§a thiáº¿t bá»‹ |
| `/api/devices/{device_id}` | DELETE | XÃ³a thiáº¿t bá»‹ vÃ  dá»¯ liá»‡u liÃªn quan |
| `/api/devices/{device_id}/button_map` | GET | Láº¥y Ã¡nh xáº¡ nÃºt báº¥m cá»§a thiáº¿t bá»‹ |
| `/api/devices/{device_id}/button_map` | PUT | Cáº­p nháº­t Ã¡nh xáº¡ nÃºt báº¥m |
| `/api/send` | POST | Gá»­i lá»‡nh IR theo commandKey |
| `/api/send_button` | POST | Gá»­i lá»‡nh IR theo buttonKey |
| `/api/send_learned` | POST | Gá»­i lá»‡nh IR Ä‘Ã£ há»c (raw data) |
| `/api/ack` | GET | Láº¥y xÃ¡c nháº­n thá»±c thi lá»‡nh tá»« Hub |
| `/api/commands` | GET | Láº¥y danh sÃ¡ch lá»‡nh cá»§a thiáº¿t bá»‹ |
| `/api/learn_start` | POST | Báº¯t Ä‘áº§u há»c lá»‡nh IR tá»« remote |
| `/api/learn_stop` | POST | Dá»«ng cháº¿ Ä‘á»™ há»c lá»‡nh IR |
| `/api/learn_result` | GET | Láº¥y káº¿t quáº£ lá»‡nh vá»«a há»c |
| `/api/presets` | GET | Láº¥y danh sÃ¡ch preset (filter theo type/brand) |
| `/api/presets/{preset_id}` | GET | Láº¥y chi tiáº¿t preset vÃ  danh sÃ¡ch lá»‡nh |
| `/api/ota/upload` | POST | Upload file firmware lÃªn server |
| `/api/ota/download/{filename}` | GET | Táº£i firmware theo tÃªn file |
| `/api/ota/download/latest` | GET | Táº£i firmware phiÃªn báº£n má»›i nháº¥t |
| `/api/ota/list` | GET | Liá»‡t kÃª cÃ¡c firmware cÃ³ sáºµn |
| `/api/ota/trigger/{device_id}` | POST | KÃ­ch hoáº¡t OTA update cho Hub |
| `/api/ota/delete/{filename}` | DELETE | XÃ³a file firmware |

## 5. Luá»“ng ÄÄƒng kÃ½ Thiáº¿t bá»‹

```mermaid
sequenceDiagram
    participant App as á»¨ng dá»¥ng
    participant API as Flask API
    participant DB as SQLite DB
    
    App->>API: POST /api/devices<br/>{deviceId, type, presetId, hubId}
    API->>DB: ThÃªm Hub (náº¿u chÆ°a cÃ³)
    API->>DB: ThÃªm Device
    
    alt CÃ³ Preset
        API->>DB: Láº¥y lá»‡nh tá»« preset_commands
        loop Vá»›i má»—i lá»‡nh
            API->>DB: Táº¡o device_commands
            API->>DB: Táº¡o device_button_map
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
    APLuá»“ng Há»c lá»‡nh IR

```mermaid
sequenceDiagram
    participant App as á»¨ng dá»¥ng
    participant API as Flask API
    participant DB as Database
    participant MQTT as MQTT Broker
    participant Hub as ESP32 Hub
    participant Remote as Remote váº­t lÃ½
    
    App->>API: POST /api/learn_start<br/>{deviceId, commandKey}
    API->>DB: LÆ°u learn_requests
    API->>MQTT: Publish cmd/learn_start
    MQTT->>Hub: Chuyá»ƒn tiáº¿p lá»‡nh
    Hub->>Hub: Báº­t cháº¿ Ä‘á»™ há»c IR
    
    Note over Hub,Remote: NgÆ°á»i dÃ¹ng áº¥n nÃºt trÃªn remote
    Remote-->>Hub: TÃ­n hiá»‡u IR (38kHz)
    Hub->>Hub: Giáº£i mÃ£ & lÆ°u raw data
    
    Hub->>MQTT: Publish tele/learn_result
    MQTT->>API: Chuyá»ƒn tiáº¿p káº¿t quáº£
    API->>DB: LÆ°u vÃ o device_commands<br/>vÃ  device_button_map
    
    App->>API: GET /api/learn_result
    APLuá»“ng Gá»­i lá»‡nh IR

```mermaid
sequenceDiagram
    participant App as á»¨ng dá»¥ng
    participant API as Flask API
    participant DB as Database
    participant MQTT as MQTT Broker
    participant Hub as ESP32 Hub
    participant Device as Thiáº¿t bá»‹ IR
    
    App->>API: POST /api/send_button<br/>{deviceId, buttonKey}
    API->>DB: Truy váº¥n hub_id vÃ  command
    
    alt Äá»‹nh dáº¡ng Raw
        API->>MQTT: cmd/send_raw + raw_data
    else Äá»‹nh dáº¡ng Protocol
        API->>MQTT: cmd/send + protocol params
    end
    
    MQTT->>Hub: Chuyá»ƒn tiáº¿p lá»‡nh
    Hub->>Device: PhÃ¡t tÃ­n hiá»‡u IR @ 38kHz
    Hub->>MQTT: Publish tele/ack
    MQTT->>API: XÃ¡c nháº­n hoÃ n thÃ nh
    API->>DB: LÆ°u ack
    
    App->>API: GET /api/ack
    API-->>App: Tráº¡ng thÃ¡i thÃ nh cÃ´ng Processing"]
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
    
    %%Luá»“ng Cáº­p nháº­t Firmware OTA

```mermaid
sequenceDiagram
    participant App as á»¨ng dá»¥ng Admin
    participant API as Flask API
    participant FS as File Storage
    participant MQTT as MQTT Broker
    participant Hub as ESP32 Hub
    
    rect rgb(255, 250, 205)
    Note over App,FS: BÆ°á»›c 1: Upload Firmware
    App->>API: POST /api/ota/upload<br/>{file, version}
    API->>FS: LÆ°u firmware_v1.2.0.bin
    API->>API: TÃ­nh MD5 hash
    API-->>App: OK {filename, md5, url}
    end
    Kiáº¿n trÃºc Server Components

```mermaid
graph TB
    subgraph FLASK["Flask Application"]
        ROUTES[Route Handlers<br/>Device/Hub/Command/Learn/OTA]
        MQTT[MQTT Layer<br/>Paho Client]
        DB[Database Layer<br/>SQLite Connection]
        FILES[File Management<br/>Upload/Download/MD5]
    end
    
    subgraph EXTERNAL["Dá»‹ch vá»¥ BÃªn ngoÃ i"]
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

## 10. Cáº¥u hÃ¬nh MÃ´i trÆ°á»ng

| Biáº¿n mÃ´i trÆ°á»ng | GiÃ¡ trá»‹ máº·c Ä‘á»‹nh | MÃ´ táº£ |
|----------------|------------------|-------|
| `DB_PATH` | `smartir.db` | ÄÆ°á»ng dáº«n file SQLite |
| `OFFLINE_SECS` | `30` | Thá»i gian coi thiáº¿t bá»‹ offline (giÃ¢y) |
| `MQTT_HOST` | HiveMQ endpoint | Äá»‹a chá»‰ MQTT Broker |
| `MQTT_PORT` | `8883` | Cá»•ng MQTT (TLS) |
| `MQTT_USER` | `your-mqtt-username` | Username MQTT |
| `MQTT_PASS` | - | Password MQTT |
| `MQTT_TLS_INSECURE` | `1` | Cho phÃ©p TLS khÃ´ng xÃ¡c thá»±c cert |
| `SEED_SIMPLE_PRESETS` | `0` | Tá»± Ä‘á»™ng seed preset demo |

## 11. TÃ³m táº¯t Luá»“ng Dá»¯ liá»‡u

1. **Client â†’ Server**: Gá»­i HTTP request Ä‘áº¿n REST API
2. **Server â†’ Database**: Äá»c/ghi thÃ´ng tin thiáº¿t bá»‹, lá»‡nh IR
3. **Server â†’ MQTT Broker**: Publish lá»‡nh Ä‘iá»u khiá»ƒn
4. **MQTT Broker â†’ ESP32**: Chuyá»ƒn tiáº¿p lá»‡nh Ä‘áº¿n Hub
5. **ESP32 â†’ MQTT Broker**: Gá»­i telemetry (ack, status, learn result)
6. **MQTT Broker â†’ Server**: Nháº­n vÃ  xá»­ lÃ½ telemetry
7. **Server â†’ Database**: LÆ°u káº¿t quáº£ vÃ o DB
8. **Client â† Server**: Tráº£ vá» response JSON cho á»©ng dá»¥ng

