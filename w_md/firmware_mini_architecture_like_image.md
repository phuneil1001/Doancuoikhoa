# Firmware_mini Architecture (Mermaid)

```mermaid
flowchart LR
  %% ========= LEFT: Controlled devices =========
  subgraph DEVICES["Thiet bi"]
    direction TB
    REMOTE["Remote Control"]
    TARGET["TV / AC / Quat"]
  end

  %% ========= CENTER: ESP32 firmware =========
  subgraph ESP["ESP32-S3 Device (Firmware_mini)"]
    direction TB
    CFG["ConfigManager<br/>DeviceId + MQTT config (NVS)"]
    NET["NetworkService<br/>WiFiManager + Reset button GPIO7"]
    MQTT_SVC["MqttService<br/>PubSubClient + TLS 8883"]
    RTOS["FreeRTOS Tasks<br/>NetTask | IrTxTask | IrLearnTask | SystemTask | OtaTask"]
    IPC["IPC<br/>cmdQueue + learnMutex"]
    IR_RX["IR Receiver<br/>GPIO14"]
    IR_TX["IR Transmitter x4<br/>GPIO9 / 10 / 11 / 12"]
    OTA["OtaService<br/>HTTP OTA + MD5 + reboot"]
    LED["Status LED<br/>GPIO4"]
  end

  %% ========= TOP CENTER: Cloud =========
  subgraph CLOUD["Cloud"]
    BROKER["MQTT Broker<br/>HiveMQ TLS 8883"]
  end

  %% ========= RIGHT TOP: Client =========
  subgraph CLIENT["Client Layer"]
    APP["Mobile App - Flutter"]
  end

  %% ========= RIGHT BOTTOM: Backend =========
  subgraph BACKEND["Backend Server"]
    API["Flask Server - Python"]
    REST["REST API endpoints"]
    BRIDGE["MQTT Bridge"]
    DB["SQLite DB"]
    OTA_HOST["OTA host<br/>firmware.bin"]
  end

  %% ========= External flow =========
  APP -->|HTTP REST| API
  API --> REST --> BRIDGE
  API --> DB
  BRIDGE <--> |MQTT/TLS| BROKER
  BROKER <--> |MQTT/TLS| MQTT_SVC
  OTA_HOST -->|HTTP GET firmware.bin| OTA

  %% ========= Device IR flow =========
  REMOTE -. hoc lenh IR .-> IR_RX
  RTOS --> IR_TX --> TARGET
  IR_RX --> RTOS

  %% ========= Internal ESP flow =========
  CFG --> NET
  CFG --> MQTT_SVC
  NET --> RTOS
  MQTT_SVC --> IPC --> RTOS
  RTOS --> MQTT_SVC
  MQTT_SVC --> OTA
  RTOS --> OTA
  RTOS --> LED

  %% ========= MQTT topic direction =========
  BROKER -->|cmd/send, cmd/send_raw| MQTT_SVC
  BROKER -->|cmd/learn_start, cmd/learn_stop| MQTT_SVC
  BROKER -->|cmd/ota| MQTT_SVC
  MQTT_SVC -->|tele/ack| BROKER
  MQTT_SVC -->|tele/learn_result| BROKER
  MQTT_SVC -->|tele/status| BROKER
  MQTT_SVC -->|tele/ota_ack| BROKER

  %% ========= Styles (similar color blocks in reference image) =========
  classDef client fill:#eaf4ff,stroke:#1f77b4,stroke-width:2px,color:#0d3b66;
  classDef backend fill:#fff2e8,stroke:#ff7f0e,stroke-width:2px,color:#6a3b00;
  classDef cloud fill:#f5ecff,stroke:#9467bd,stroke-width:2px,color:#452c63;
  classDef esp fill:#edf7ed,stroke:#2ca02c,stroke-width:2px,color:#124d12;
  classDef device fill:#f7f7f7,stroke:#666,stroke-width:1.6px,color:#222;
  classDef io fill:#fff,stroke:#333,stroke-width:1.2px,color:#111;

  class APP client;
  class API,REST,BRIDGE,DB,OTA_HOST backend;
  class BROKER cloud;
  class CFG,NET,MQTT_SVC,RTOS,IPC,OTA esp;
  class REMOTE,TARGET,IR_RX,IR_TX,LED device;
```

## Firmware_mini Architecture (ESP32 Simplified)

```mermaid
flowchart LR
  %% ========= LEFT: Controlled devices =========
  subgraph DEVICES["Thiet bi"]
    direction TB
    REMOTE["Remote Control"]
    TARGET["TV / AC / Quat"]
  end

  %% ========= CENTER: ESP32 firmware (simplified) =========
  subgraph ESP2["ESP32-S3 Device (Firmware_mini) - Simplified"]
    direction TB
    CORE["Firmware Core<br/>FreeRTOS tasks + FSM"]
    NET2["Network + MQTT<br/>WiFiManager + MqttService"]
    IR2["IR I/O<br/>RX GPIO14 | TX GPIO9/10/11/12"]
    OTA2["OTA + Status<br/>OtaService + LED GPIO4"]
  end

  %% ========= TOP CENTER: Cloud =========
  subgraph CLOUD["Cloud"]
    BROKER["MQTT Broker<br/>HiveMQ TLS 8883"]
  end

  %% ========= RIGHT TOP: Client =========
  subgraph CLIENT["Client Layer"]
    APP["Mobile App - Flutter"]
  end

  %% ========= RIGHT BOTTOM: Backend =========
  subgraph BACKEND["Backend Server"]
    API["Flask Server - Python"]
    REST["REST API endpoints"]
    BRIDGE["MQTT Bridge"]
    DB["SQLite DB"]
    OTA_HOST["OTA host<br/>firmware.bin"]
  end

  %% ========= External flow =========
  APP -->|HTTP REST| API
  API --> REST --> BRIDGE
  API --> DB
  BRIDGE <--> |MQTT/TLS| BROKER
  BROKER <--> |MQTT/TLS| NET2
  OTA_HOST -->|HTTP GET firmware.bin| OTA2

  %% ========= Device IR flow =========
  REMOTE -. hoc lenh IR .-> IR2
  CORE --> IR2 --> TARGET

  %% ========= Internal ESP flow =========
  NET2 --> CORE
  CORE --> NET2
  CORE --> OTA2

  %% ========= MQTT topic direction =========
  BROKER -->|cmd/send, cmd/send_raw| NET2
  BROKER -->|cmd/learn_start, cmd/learn_stop| NET2
  BROKER -->|cmd/ota| NET2
  NET2 -->|tele/ack, tele/learn_result| BROKER
  NET2 -->|tele/status, tele/ota_ack| BROKER

  %% ========= Styles =========
  classDef client fill:#eaf4ff,stroke:#1f77b4,stroke-width:2px,color:#0d3b66;
  classDef backend fill:#fff2e8,stroke:#ff7f0e,stroke-width:2px,color:#6a3b00;
  classDef cloud fill:#f5ecff,stroke:#9467bd,stroke-width:2px,color:#452c63;
  classDef esp fill:#edf7ed,stroke:#2ca02c,stroke-width:2px,color:#124d12;
  classDef device fill:#f7f7f7,stroke:#666,stroke-width:1.6px,color:#222;

  class APP client;
  class API,REST,BRIDGE,DB,OTA_HOST backend;
  class BROKER cloud;
  class CORE,NET2,IR2,OTA2 esp;
  class REMOTE,TARGET device;
```
