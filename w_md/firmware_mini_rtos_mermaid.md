# Lưu đồ RTOS (tổng quan) - Firmware_mini ESP32-S3 SmartIR

```mermaid
flowchart TB
  Start([Bắt đầu]) --> Setup["<b>setup()</b><br/>Serial 115200<br/>GPIO init LED_PIN=4<br/>ConfigManager init<br/>Device ID từ ChipID<br/>MQTT config"]
  Setup --> IPC["Tạo IPC<br/>cmdQueue (size 10)<br/>learnMutex"]
  IPC --> InitHW["Init phần cứng<br/>IRsend (GPIO 9,10,11,12)<br/>IRrecv (GPIO 14)<br/>WiFi qua NetworkService"]
  InitHW --> CreateTasks["Tạo 5 FreeRTOS Tasks"]

  CreateTasks --> NetTask["<b>NetTask</b><br/>Priority 1 · Core 0<br/>Stack 8192B"]
  CreateTasks --> IrTxTask["<b>IrTxTask</b><br/>Priority 2 · Core 1<br/>Stack 4096B"]
  CreateTasks --> IrLearnTask["<b>IrLearnTask</b><br/>Priority 1 · Core 1<br/>Stack 6144B"]
  CreateTasks --> SystemTask["<b>SystemTask</b><br/>Priority 1 · Core 0<br/>Stack 4096B"]
  CreateTasks --> OtaTask["<b>OtaTask</b><br/>Priority 1 · Core 0<br/>Stack 8192B"]

  CreateTasks --> LoopEnd["loop() → vTaskDelete(NULL)"]

  %% ── Luồng dữ liệu ──
  MQTT[(MQTT Broker<br/>HiveMQ TLS)] -- "/cmd/send" --> NetTask
  MQTT -- "/cmd/learn" --> NetTask
  MQTT -- "/cmd/ota" --> NetTask

  NetTask -- "cmdQueue<br/>(xQueueSend)" --> IrTxTask
  NetTask -- "learnState = WAITING<br/>(learnMutex)" --> IrLearnTask
  NetTask -- "otaService.request()" --> OtaTask

  IrTxTask -- "/ack" --> MQTT
  IrLearnTask -- "/learn_result" --> MQTT
  SystemTask -- "/status (5s)" --> MQTT
  OtaTask -- "progress" --> MQTT

  IrTxTask --> IRTX[[IR TX<br/>4 pins GPIO 9-12]]
  IrLearnTask --> IRRX[[IR RX<br/>GPIO 14]]

  SystemTask -. "giám sát WiFi/MQTT<br/>LED status GPIO 4" .-> NetTask
```

---

## Chi tiết từng Task

### 1. NetTask — Mạng & MQTT

```mermaid
flowchart TD
  NT_Start([NetTask start]) --> NT_InitMQTT["mqttService.begin()"]
  NT_InitMQTT --> NT_Loop{Loop mỗi 50ms}

  NT_Loop --> NT_WiFi{"WiFi<br/>connected?"}
  NT_WiFi -- Không --> NT_Reconnect["WiFi.reconnect()<br/>chờ 5s"]
  NT_Reconnect --> NT_Loop

  NT_WiFi -- Có --> NT_MQTT{"MQTT<br/>connected?"}
  NT_MQTT -- Không --> NT_MQTTReconn["mqttService.reconnect()<br/>subscribe topics"]
  NT_MQTTReconn --> NT_Loop

  NT_MQTT -- Có --> NT_MQTTLoop["mqttService.loop()<br/>xử lý message"]
  NT_MQTTLoop --> NT_NetLoop["networkService.loop()<br/>kiểm tra Reset Button"]
  NT_NetLoop --> NT_Loop
```

### 2. IrTxTask — Phát IR

```mermaid
flowchart TD
  TX_Start([IrTxTask start]) --> TX_Wait["xQueueReceive(cmdQueue)<br/>chờ lệnh"]
  TX_Wait --> TX_Type{"msg.type?"}

  TX_Type -- RAW --> TX_Raw["irSend.sendRaw()"]
  TX_Type -- PROTOCOL --> TX_Proto{"protocol?"}
  TX_Type -- AC_STATE --> TX_AC["irAc.sendAc()"]

  TX_Proto -- NEC --> TX_NEC["irSend.sendNEC()"]
  TX_Proto -- SONY --> TX_SONY["irSend.sendSony()"]
  TX_Proto -- SAMSUNG --> TX_SAM["irSend.sendSamsung()"]
  TX_Proto -- PANASONIC --> TX_PAN["irSend.sendPanasonic()"]
  TX_Proto -- LG --> TX_LG["irSend.sendLG()"]
  TX_Proto -- DAIKIN/... --> TX_OTHER["irSend.send(protocol)"]

  TX_Raw --> TX_Ack["Publish /ack qua MQTT"]
  TX_NEC --> TX_Ack
  TX_SONY --> TX_Ack
  TX_SAM --> TX_Ack
  TX_PAN --> TX_Ack
  TX_LG --> TX_Ack
  TX_OTHER --> TX_Ack
  TX_AC --> TX_Ack

  TX_Ack --> TX_Wait
```

### 3. IrLearnTask — Học lệnh IR

```mermaid
flowchart TD
  LR_Start([IrLearnTask start]) --> LR_Check{"learnState?"}

  LR_Check -- DISABLED --> LR_Sleep["vTaskDelay 200ms"]
  LR_Sleep --> LR_Check

  LR_Check -- WAITING --> LR_Decode{"irRecv.decode()<br/>có tín hiệu?"}
  LR_Decode -- Có --> LR_Extract["Trích protocol<br/>+ bits + rawData"]
  LR_Extract --> LR_Publish["Publish /learn_result<br/>learnState = RECEIVED"]
  LR_Publish --> LR_Check

  LR_Decode -- Không --> LR_Timeout{"Hết 30s?"}
  LR_Timeout -- Có --> LR_TOut["learnState = TIMEOUT<br/>Publish timeout"]
  LR_TOut --> LR_Check
  LR_Timeout -- Không --> LR_Wait["vTaskDelay 10ms"]
  LR_Wait --> LR_Check

  LR_Check -- CANCELLED --> LR_Cancel["learnState = DISABLED"]
  LR_Cancel --> LR_Check
```

### 4. SystemTask — FSM hệ thống & LED

```mermaid
flowchart TD
  SYS_Start([SystemTask start]) --> SYS_Loop{Loop}

  SYS_Loop --> SYS_State{"systemState?"}

  SYS_State -- BOOTING --> SYS_Boot["LED blink 200ms<br/>→ CONNECTING"]
  SYS_State -- CONNECTING --> SYS_Conn{"WiFi+MQTT OK?"}
  SYS_Conn -- Có --> SYS_Run["systemState = RUNNING"]
  SYS_Conn -- Không --> SYS_ConnLED["LED blink 500ms"]

  SYS_State -- RUNNING --> SYS_RunLED["LED sáng liên tục"]
  SYS_State -- LEARNING --> SYS_LearnLED["LED blink nhanh 100ms"]
  SYS_State -- OTA_UPDATE --> SYS_OtaLED["LED blink rất nhanh 50ms"]
  SYS_State -- ERROR --> SYS_ErrLED["LED: 2 nháy nhanh + nghỉ"]

  SYS_Boot --> SYS_HB
  SYS_Run --> SYS_HB
  SYS_ConnLED --> SYS_HB
  SYS_RunLED --> SYS_HB
  SYS_LearnLED --> SYS_HB
  SYS_OtaLED --> SYS_HB
  SYS_ErrLED --> SYS_HB

  SYS_HB["Heartbeat /status mỗi 5s"] --> SYS_Loop
```

### 5. OtaTask — Cập nhật OTA

```mermaid
flowchart TD
  OTA_Start([OtaTask start]) --> OTA_Loop{"Mỗi 500ms<br/>có OTA request?"}
  OTA_Loop -- Không --> OTA_Loop
  OTA_Loop -- Có --> OTA_DL["Download firmware từ URL"]
  OTA_DL --> OTA_MD5{"Verify MD5?"}
  OTA_MD5 -- OK --> OTA_Flash["Ghi flash + reboot"]
  OTA_MD5 -- Sai --> OTA_Fail["Báo lỗi qua MQTT"]
  OTA_Fail --> OTA_Loop
```

---

## State Machine tổng hợp

```mermaid
stateDiagram-v2
  [*] --> BOOTING
  BOOTING --> CONNECTING : init xong
  CONNECTING --> RUNNING : WiFi + MQTT OK
  CONNECTING --> ERROR : timeout
  RUNNING --> LEARNING : /cmd/learn
  LEARNING --> RUNNING : received / timeout / cancel
  RUNNING --> OTA_UPDATE : /cmd/ota
  OTA_UPDATE --> BOOTING : flash xong (reboot)
  OTA_UPDATE --> ERROR : OTA thất bại
  ERROR --> CONNECTING : retry
```

---

## Phân bổ Core & Priority

| Task | Priority | Core | Stack | Delay |
|------|----------|------|-------|-------|
| **IrTxTask** | **2** (cao nhất) | Core 1 | 4096B | Block on queue |
| IrLearnTask | 1 | Core 1 | 6144B | 10–200ms |
| NetTask | 1 | Core 0 | 8192B | 50ms |
| SystemTask | 1 | Core 0 | 4096B | — |
| OtaTask | 1 | Core 0 | 8192B | 500ms |

## IPC & Đồng bộ

| Object | Loại | Dùng cho |
|--------|------|----------|
| `cmdQueue` | Queue (size 10) | NetTask → IrTxTask: gửi lệnh IR |
| `learnMutex` | Mutex | Bảo vệ `learnState` giữa các task |

## GPIO Map

| GPIO | Chức năng |
|------|-----------|
| 4 | LED trạng thái |
| 7 | Nút Reset WiFi (giữ 5s) |
| 9 | IR TX #1 (chính) |
| 10 | IR TX #2 |
| 11 | IR TX #3 |
| 12 | IR TX #4 |
| 14 | IR RX |
