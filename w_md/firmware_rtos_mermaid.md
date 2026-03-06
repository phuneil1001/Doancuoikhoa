# Lưu đồ RTOS (tổng quan) - Firmware ESP32-S3 SmartIR

```mermaid
flowchart TB
  Start([Bắt đầu]) --> Setup["setup(): init HW + cấu hình"]
  Setup --> CreateTasks["Tạo IPC + tạo FreeRTOS tasks"]

  CreateTasks --> NetTask["NetTask<br/><b>P1 | Core 0</b><br/>WiFi + MQTT loop"]
  CreateTasks --> IrTxTask["IrTxTask<br/><b>P2 | Core 1</b><br/>Phát IR"]
  CreateTasks --> IrLearnTask["IrLearnTask<br/><b>P1 | Core 1</b><br/>Học IR"]
  CreateTasks --> SystemTask["SystemTask<br/><b>P1 | Core 0</b><br/>FSM + LED + heartbeat"]
  CreateTasks --> OtaTask["OtaTask<br/><b>P1 | Core 0</b><br/>OTA update"]

  %% Luồng chính (tổng quan)
  MQTT[(MQTT Broker)] --> NetTask
  NetTask --> IrTxTask --> IR[[IR TX]]
  NetTask --> IrLearnTask --> MQTT
  NetTask --> OtaTask --> OTA[(OTA Server)]
  SystemTask -. giám sát .-> NetTask
```

## Priority / Core
- `IrTxTask`: Priority 2 (cao nhất), Core 1
- Các task còn lại: Priority 1, Core như trên sơ đồ
