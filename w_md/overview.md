```mermaid
graph LR
    A[📱 Mobile App<br/>Flutter<br/>iOS/Android]
    B[🖥️ Flask Server<br/>REST API + MQTT Bridge<br/>SQLite Database]
    C[☁️ MQTT Broker<br/>HiveMQ Cloud<br/>TLS 8883]
    D[🔌 ESP32-S3<br/>Smart IR Hub<br/>FreeRTOS]
    E[📺 Thiết bị IR<br/>TV / AC / Quạt]
    
    A -->|HTTP/REST<br/>JSON| B
    B -->|MQTT/TLS<br/>Publish/Subscribe| C
    C -->|WiFi<br/>smartir/hubId/*| D
    D -->|IR 38kHz<br/>Phát lệnh| E
    E -.->|IR Signal<br/>Học lệnh| D
    
    style A fill:#E1F5FF,stroke:#0288D1,stroke-width:3px
    style B fill:#FFF4E1,stroke:#F57C00,stroke-width:3px
    style C fill:#F0E1FF,stroke:#7B1FA2,stroke-width:3px
    style D fill:#E1FFE1,stroke:#388E3C,stroke-width:3px
    style E fill:#FFE1E1,stroke:#D32F2F,stroke-width:3px
```

### Luồng hoạt động chính:
1. **Mobile App** gửi lệnh điều khiển qua HTTP REST API
2. **Flask Server** xử lý và chuyển đổi sang MQTT message
3. **MQTT Broker** chuyển tiếp message đến ESP32
4. **ESP32** phát tín hiệu hồng ngoại 38kHz
5. **Thiết bị IR** nhận và thực thi lệnh (hoặc gửi lại để học lệnh)

---

## Sơ đồ Chi tiết

```mermaid
graph TB
    subgraph Client [📱 Client Layer]
        App[Mobile App - Flutter]
        AppUI[UI: Home/Control/Learn/OTA]
        AppState[State: Provider]
        AppAPI[API Client]
    end
    
    subgraph Backend [🖥️ Backend Server]
        Flask[Flask Server - Python]
        FlaskAPI[REST API Endpoints]
        MQTTBridge[MQTT Bridge]
        Database[(SQLite DB)]
    end
    
    subgraph Cloud [☁️ Cloud]
        MQTT[MQTT Broker<br/>HiveMQ TLS 8883]
    end
    
    subgraph Device [🔌 ESP32 Device]
        ESP32[ESP32-S3 Hub]
        FreeRTOS[FreeRTOS Tasks]
        IRTx[IR Transmitter]
        IRRx[IR Receiver]
    end
    
    subgraph External [🏠 Thiết bị]
        Devices[TV / AC / Quạt]
        Remote[Remote Control]
    end
    
    App --> AppUI --> AppState --> AppAPI
    AppAPI -->|HTTP REST| Flask
    Flask --> FlaskAPI --> MQTTBridge --> Database
    MQTTBridge <-->|MQTT/TLS| MQTT
    MQTT <-->|WiFi| ESP32
    ESP32 --> FreeRTOS --> IRTx --> Devices
    Remote -.-> IRRx -.-> FreeRTOS
    
    style App fill:#E1F5FF,stroke:#0288D1,stroke-width:3px
    style Flask fill:#FFF4E1,stroke:#F57C00,stroke-width:3px
    style MQTT fill:#F0E1FF,stroke:#7B1FA2,stroke-width:2px
    style ESP32 fill:#E1FFE1,stroke:#388E3C,stroke-width:3px
    style Devices fill:#FFE1E1,stroke:#D32F2F,stroke-width:2px
```