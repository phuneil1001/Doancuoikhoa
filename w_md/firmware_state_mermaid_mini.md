# Sơ đồ trạng thái - Firmware_mini / Firmware_full (khớp code mới)


```mermaid
---
config:
  layout: elk
---
stateDiagram-v2
  direction TB

  state "🔧 KHỞI_ĐỘNG" as KHOI_DONG
  state "📶 KẾT_NỐI_MẠNG" as DANG_KET_NOI
  state "✅ SẴN_SÀNG" as DANG_CHAY
  state "📡 ĐANG_HỌC" as DANG_HOC
  state "⚡ CẬP_NHẬT_OTA" as CAP_NHAT_OTA
  state "❌ LỖI" as LOI

  classDef bigState font-size:300px,stroke-width:40px;
  class KHOI_DONG,DANG_KET_NOI,DANG_CHAY,DANG_HOC,CAP_NHAT_OTA,LOI bigState;

  [*] --> KHOI_DONG: Bật nguồn
  KHOI_DONG --> DANG_KET_NOI: Phần cứng OK
  DANG_KET_NOI --> DANG_CHAY: WiFi + MQTT OK

  DANG_CHAY --> DANG_HOC: Nhận lệnh học
  DANG_HOC --> DANG_CHAY: Hoàn tất học

  DANG_CHAY --> CAP_NHAT_OTA: Nhận lệnh OTA
  CAP_NHAT_OTA --> [*]: OTA thành công -> ESP.restart()

  DANG_CHAY --> DANG_KET_NOI: Mất WiFi hoặc MQTT < 60 giây
  DANG_KET_NOI --> LOI: Mất WiFi hoặc MQTT >= 60 giây
  LOI --> DANG_KET_NOI: Khởi động lại/kết nối lại

  note right of KHOI_DONG
  🔧 Khởi tạo GPIO, NVS, IR
    💡 LED: Nhấp nháy khi KHỞI_ĐỘNG (200ms)
  end note
  note right of DANG_KET_NOI
  📶 Cấu hình/kết nối WiFi + MQTT
    💡 LED: Nhấp nháy chậm (500ms)
  end note
  note right of DANG_CHAY
  ✅ Trạng thái chờ lệnh
    💓 Nhịp tim gửi trạng thái mỗi 5 giây (nếu MQTT OK)
    💡 LED: Sáng liên tục
  end note
  note right of DANG_HOC
  📡 Đang học IR
    💡 LED: Nhấp nháy nhanh (100ms)
  end note
  note right of CAP_NHAT_OTA
  ⚡ Đang cập nhật OTA
    💡 LED: Nhấp nháy rất nhanh (50ms)
  end note
  note right of LOI
  ⚠️ Lỗi mạng kéo dài (mất WiFi hoặc MQTT >= 60 giây)
    ⚠️ Các trạng thái khác gặp lỗi nghiêm trọng cũng gom về đây
    💡 LED: Nhấp nháy chậm 2 giây/lần
  end note
```
