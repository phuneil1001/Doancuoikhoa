# Smart IR System Architecture (Mermaid)

## Sơ đồ Tổng quan

```mermaid
flowchart TB
    subgraph APP["📱 Mobile App (Flutter)"]
        direction TB
        A1[Home Screen]
        A2[Device Control]
        A3[IR Learning]
        A4[OTA Manager]
        A5[API Client]
        A6[State Management]
    end

    subgraph SERVER["🖥️ Backend Server (Flask)"]
        direction TB
        S1[REST API]
        S2[MQTT Bridge]
        S3[OTA Server]
        subgraph DB["💾 SQLite"]
            D1[ir_hubs]
            D2[devices]
            D3[presets]
            D4[commands]
        end
    end

    subgraph MQTT["☁️ MQTT Broker (HiveMQ)"]
        M1[TLS:8883]
    end

    subgraph HUB["🔌 Smart IR Hub (ESP32-S3)"]
        direction TB
        
        subgraph FSM["🔄 FSM"]
            F1[BOOTING]
            F2[WIFI_CONFIG]
            F3[RUNNING]
            F4[LEARNING]
        end
        
        subgraph APPSVCS["📦 Application Services"]
            H1[MqttService]
            H2[IrService]
            H3[NetworkService]
            H4[OtaService]
            H5[ConfigManager]
        end
        
        subgraph RTOS["⚙️ FreeRTOS"]
            R1[Scheduler]
            R2[NetTask]
            R3[IrTxTask]
            R4[IrLearnTask]
            R5[OtaTask]
            R6[SystemTask]
            R7[Queue/Semaphore]
        end
        
        subgraph ARDUINO["🛠️ Arduino Framework"]
            E1[WiFi Library]
            E2[GPIO/Digital IO]
            E3[Preferences/NVS]
        end
        
        subgraph PERIPH["🔧 Peripherals"]
            P1[IR TX GPIO12]
            P2[IR RX GPIO14]
            P3[WiFi 802.11]
            P4[NVS Flash]
            P5[LED GPIO4]
            P6[Reset BTN GPIO16]
        end
        
        subgraph HW["🖥️ Hardware"]
            HW1[ESP32-S3 CPU]
            HW2[Flash 16MB]
            HW3[PSRAM 8MB]
        end
    end

    %% Connections
    A5 -->|HTTP/REST| S1
    S2 <-->|MQTT/TLS| M1
    M1 <-->|MQTT/TLS| H1
    S3 -->|HTTP OTA| H4
    
    FSM --> H1
    FSM --> H2
    
    H1 --> R2
    H2 --> R3
    H2 --> R4
    H4 --> R5
    R2 --> R7
    R3 --> R7
    R4 --> R7
    
    R1 --> ARDUINO
    ARDUINO --> PERIPH
    PERIPH --> HW

    S1 --> DB
    S2 --> DB
```

## Sơ đồ Luồng Dữ liệu

```mermaid
sequenceDiagram
    participant App as 📱 Flutter App
    participant Flask as 🖥️ Flask Server
    participant MQTT as ☁️ MQTT Broker
    participant ESP as 🔌 ESP32 Hub
    participant Device as 📺 IR Device

    Note over App,Device: 1. Gửi lệnh IR (Send Command)
    App->>Flask: POST /api/send
    Flask->>MQTT: Publish cmd/send
    MQTT->>ESP: cmd/send {protocol, value}
    ESP->>Device: IR Signal 38kHz
    ESP->>MQTT: Publish tele/ack
    MQTT->>Flask: tele/ack {success}
    Flask->>App: GET /api/ack

    Note over App,Device: 2. Học lệnh IR (Learn Command)
    App->>Flask: POST /api/learn_start
    Flask->>MQTT: Publish cmd/learn_start
    MQTT->>ESP: cmd/learn_start {commandKey}
    Device-->>ESP: IR Signal (from remote)
    ESP->>MQTT: Publish tele/learn_result
    MQTT->>Flask: tele/learn_result {raw_data}
    Flask->>App: GET /api/learn_result

    Note over App,Device: 3. OTA Update
    App->>Flask: POST /api/ota/start
    Flask->>MQTT: Publish cmd/ota
    MQTT->>ESP: cmd/ota {url, md5}
    ESP->>Flask: HTTP GET /ota/firmware.bin
    Flask-->>ESP: Binary firmware
    ESP->>ESP: Flash & Reboot
    ESP->>MQTT: Publish tele/ota_ack
```

## Sơ đồ Trạng thái FSM

```mermaid
stateDiagram-v2
    [*] --> BOOTING
    BOOTING --> WIFI_CONFIG: No WiFi saved
    BOOTING --> MQTT_CONNECTING: WiFi connected
    WIFI_CONFIG --> MQTT_CONNECTING: Config saved
    MQTT_CONNECTING --> RUNNING: MQTT connected
    MQTT_CONNECTING --> WIFI_CONFIG: Connection failed
    RUNNING --> LEARNING: learn_start received
    LEARNING --> RUNNING: learn_result sent
    LEARNING --> RUNNING: timeout
    RUNNING --> OTA_UPDATE: ota received
    OTA_UPDATE --> [*]: Reboot
```

## Sơ đồ Component ESP32

```mermaid
graph TB
    subgraph "ESP32-S3 Smart IR Hub"
        subgraph "Application Layer"
            MQTT[MqttService<br/>MQTT Client TLS]
            IR[IrService<br/>IRremoteESP8266]
            NET[NetworkService<br/>WiFiManager]
            OTA[OtaService<br/>HTTP OTA]
            CFG[ConfigManager<br/>NVS Storage]
        end
        
        subgraph "FreeRTOS Layer"
            NT[NetTask<br/>WiFi + MQTT Loop]
            TXT[IrTxTask<br/>Send IR Commands]
            LRN[IrLearnTask<br/>Receive IR Signals]
            OTAT[OtaTask<br/>Firmware Update]
            SYST[SystemTask<br/>FSM + LED + Heartbeat]
            Q[Queue<br/>Command Buffer]
            S[Semaphore<br/>Learn Mutex]
        end
        
        subgraph "Arduino Core / Hardware Abstraction"
            GPIO12[GPIO12<br/>IR LED TX]
            GPIO14[GPIO14<br/>IR Receiver RX]
            WIFI[WiFi<br/>802.11 b/g/n]
            NVS[Preferences<br/>NVS Storage]
        end
    end
    
    MQTT --> NT
    IR --> TXT
    IR --> LRN
    NET --> NT
    OTA --> OTAT
    CFG --> NVS
    
    NT --> Q
    TXT --> Q
    LRN --> S
    
    TXT --> GPIO12
    LRN --> GPIO14
    NT --> WIFI
```
