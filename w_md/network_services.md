# Network Services Diagram

## Flow of network responsibilities
```mermaid
flowchart TB
    subgraph "System boundary"
        App[Flutter mobile app]
        Flask[Flask REST + MQTT bridge]
        MQTT[MQTT Broker (HiveMQ)]
        NetworkService[ESP32 NetworkService]
        WiFiManager[WiFiManager::autoConnect("SmartIR_<ID>", "12345678")]
        Config[ConfigManager → device_id]
        Button[Reset button (GPIO47) ↓ 5s hold]
        Reset[WiFi reset → WiFiManager.resetSettings → ESP.restart()]
        MqttClient[MqttService pointer]
    end

    App -->|HTTP/REST| Flask
    Flask -->|MQTT/TLS| MQTT
    MQTT -->|MQTT/TLS| NetworkService
    NetworkService --> WiFiManager
    NetworkService --> Config
    NetworkService --> MqttClient
    Button -->|long press| Reset
    Reset --> WiFiManager
    Reset -->|restart| ESP32[ESP32-S3]
```

## Sequence of NetworkService actions
```mermaid
sequenceDiagram
    participant NS as NetworkService
    participant CFG as ConfigManager
    participant WM as WiFiManager
    participant BTN as Reset Button FSM
    participant MQTT as MqttService

    NS->>CFG: getDeviceId()
    NS->>WM: autoConnect("SmartIR_<ID>", "12345678")
    alt failed
        WM-->>NS: connection failed
        Note right of NS: ESP.restart()
    else connected
        WM-->>NS: WiFi ready
        NS-->>MQTT: handoff pointer (future hooks)
    end

    loop loop()
        NS->>BTN: checkResetButton()
        BTN-->>NS: state change (press/hold)
        alt triggered
            NS->>WM: resetSettings()
            WM-->>NS: cleared
            NS->>ESP32: restart
        end
    end
```

## Notes
- The `NetworkService` centralizes WiFi setup and reset logic, using `ConfigManager` for naming and relaying a `MqttService` pointer to keep higher layers aware of connectivity.
- A 5 s hold on GPIO47 invokes `resetWiFiSettings()`, which clears stored credentials via `WiFiManager.resetSettings()` and reboots the ESP32-S3 so the onboarding flow restarts.

