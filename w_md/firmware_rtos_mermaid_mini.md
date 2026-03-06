# Lưu đồ RTOS - Firmware_mini (bản đơn giản)

```mermaid
flowchart TB
  Start([Bắt đầu]) --> Init["Kiểm tra và khởi tạo phần cứng<br/>Serial, GPIO, IR, WiFi"]
  Init --> CheckCfg{"Đã cấu hình WiFi/MQTT?"}

  CheckCfg -->|Chưa| Config["Cấu hình thiết bị<br/>WiFi + MQTT"]
  Config --> CheckCfg

  CheckCfg -->|Rồi| CreateIPC["Khởi tạo FreeRTOS<br/>Tạo Queue + Mutex"]
  CreateIPC --> CreateTasks["Tạo 5 task chạy song song"]

  CreateTasks --> NetTask["NetTask | P1 | Core 0 | 50ms<br/>WiFi + MQTT"]
  CreateTasks --> IrTxTask["IrTxTask | P2 | Core 1 | Block on queue<br/>Gửi lệnh IR"]
  CreateTasks --> IrLearnTask["IrLearnTask | P1 | Core 1 | 10-100ms theo state<br/>Học tín hiệu IR"]
  CreateTasks --> SystemTask["SystemTask | P1 | Core 0 | 100ms<br/>Giám sát hệ thống"]
  CreateTasks --> OtaTask["OtaTask | P1 | Core 0 | 500ms<br/>Cập nhật OTA"]

  NetTask --> NetLoop((Loop))
  NetLoop --> NetTask

  IrTxTask --> TxLoop((Loop))
  TxLoop --> IrTxTask

  IrLearnTask --> LearnLoop((Loop))
  LearnLoop --> IrLearnTask

  SystemTask --> SysLoop((Loop))
  SysLoop --> SystemTask

  OtaTask --> OtaLoop((Loop))
  OtaLoop --> OtaTask
```

## Ghi chú nhanh
- IrTxTask ưu tiên cao nhất để phát IR ít trễ.
- cmdQueue: NetTask -> IrTxTask.
- learnState + mutex: NetTask/MQTT -> IrLearnTask.

## Glossary RTOS
- RTOS: hệ điều hành thời gian thực, ưu tiên đáp ứng đúng thời điểm.
- Task: đơn vị công việc chạy độc lập trong hệ thống.
- Scheduler: bộ lập lịch quyết định task nào được CPU chạy.
- Priority: độ ưu tiên task; số cao hơn thì được ưu tiên hơn.
- Core: lõi CPU; ESP32-S3 có 2 core để chạy song song.
- Queue: kênh gửi/nhận message giữa các task.
- Mutex: khóa bảo vệ dữ liệu dùng chung, tránh tranh chấp.
- Blocking: task ngủ chờ sự kiện (ví dụ chờ queue), không tốn CPU liên tục.
- vTaskDelay: tạm dừng task trong một khoảng thời gian để task khác chạy.
