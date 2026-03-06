# ERD moi theo he thong SmartIR (layout giong anh mau)

## 1) So do ERD (core tables - dung cho tai lieu ky thuat)

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "dieu khien"
    devices ||--o{ device_commands : "chua lenh"
    devices ||--o{ device_button_map : "anh xa nut UI"
    devices }o--|| presets : "khoi tao tu preset"
    presets ||--o{ preset_commands : "chua lenh mau"
    device_commands ||--o{ device_button_map : "duoc gan vao button"

    ir_hubs {
        TEXT hub_id PK
        TEXT name
        TEXT mqtt_topic
        INTEGER last_seen
        TEXT status_payload
        INTEGER added
    }

    devices {
        TEXT device_id PK
        TEXT name
        TEXT type
        TEXT room
        INTEGER preset_id FK
        TEXT hub_id FK
        INTEGER last_seen
        TEXT status_payload
    }

    device_commands {
        INTEGER id PK
        TEXT device_id FK
        TEXT command_key
        TEXT source
        TEXT ir_format
        TEXT protocol
        INTEGER nbits
        INTEGER address
        INTEGER command
        INTEGER value
        TEXT raw_data_json
        TEXT state_hex
        INTEGER freq_khz
        INTEGER repeat
        TEXT mode
        INTEGER temp
        TEXT fan
        TEXT extra_json
        INTEGER updated_at
    }

    device_button_map {
        TEXT device_id PK_FK
        TEXT button_key PK
        TEXT command_key
    }

    presets {
        INTEGER id PK
        TEXT type
        TEXT brand
        TEXT model
        TEXT display_name
        TEXT layout_version
    }

    preset_commands {
        INTEGER id PK
        INTEGER preset_id FK
        TEXT button_key
        TEXT label_vi
        TEXT ir_format
        TEXT protocol
        INTEGER nbits
        INTEGER address
        INTEGER command
        INTEGER value
        TEXT raw_data_json
        TEXT state_hex
        INTEGER freq_khz
        INTEGER repeat
        TEXT mode
        INTEGER temp
        TEXT fan
        TEXT extra_json
    }
```

## 2) So do ERD layout slide (giong anh mau)

```mermaid
flowchart TB
    H["ir_hubs<br/>PK: hub_id<br/>name, mqtt_topic, last_seen, status_payload, added"]
    D["devices<br/>PK: device_id<br/>name, type, room<br/>FK: hub_id, preset_id<br/>last_seen, status_payload"]
    DC["device_commands<br/>PK: id<br/>FK: device_id<br/>command_key, source, ir_format<br/>protocol/raw_data_json/...<br/>updated_at"]
    DBM["device_button_map<br/>PK: (device_id, button_key)<br/>FK logic: command_key -> device_commands"]
    P["presets<br/>PK: id<br/>type, brand, model<br/>display_name, layout_version"]
    PC["preset_commands<br/>PK: id<br/>FK: preset_id<br/>button_key, ir_format<br/>protocol/raw_data_json/..."]

    H -->|"1 - n"| D
    D -->|"1 - n"| DC
    D -->|"1 - n"| DBM
    D -->|"n - 1 (optional)"| P
    P -->|"1 - n"| PC
    DC -->|"1 - n (logic map)"| DBM
```

## 3) Bo cuc trinh bay (giong anh)

- Top: `ir_hubs`
- Center: `devices` (thuc the trung tam)
- Left: `device_commands`
- Bottom center: `device_button_map`
- Right: `presets`
- Bottom right: `preset_commands`

## 4) Luu y dong bo voi backend that

- ERD tren da dong bo voi schema trong `Backend/app.py` va `Backend/smartir.db`.
- He thong con co bang van hanh: `ack`, `ack_history`, `learn_result`, `learn_requests`, `fullstate_auto_map`, `voice_map`, `button_templates`.
- SQLite hien tai quan ly quan he chu yeu bang logic API (khong khai bao FOREIGN KEY vat ly trong schema).

## 5) Doan thuyet trinh ngan (theo tung khoi)

> Trong so do nay, khoi trung tam la `devices`, vi moi thao tac dieu khien deu di qua thiet bi cu the.  
> O phia tren, `ir_hubs` quan ly cac hub ESP32, va moi hub co the dieu khien nhieu `devices` theo quan he 1-n.  
> Ben trai, `device_commands` la tap lenh thuc te cua tung thiet bi, gom ca lenh preset va lenh hoc duoc.  
> Phia duoi trung tam, `device_button_map` la lop anh xa giao dien: moi nut tren app se tro toi `command_key` tuong ung, giup UI linh hoat va co the doi layout ma khong doi du lieu lenh.  
> Ben phai, `presets` la thu vien mau theo loai, hang va model thiet bi; tu day backend khoi tao nhanh cho thiet bi moi.  
> O duoi ben phai, `preset_commands` chua bo lenh goc cua tung preset, sau do duoc sao chep sang `device_commands` khi tao device tu preset.  
> Tong ket, mo hinh nay tach ro 3 lop: Hub - Device - Command, va co them lop mapping UI de dam bao kha nang mo rong, hoc lenh, va van hanh on dinh trong he thong SmartIR.

## 6) Ban thuyet trinh ~2 phut (doc lien mach)

Hom nay em trinh bay ERD backend cua he thong SmartIR.  
Trong mo hinh nay, bang trung tam la `devices`, vi moi lenh dieu khien deu gan voi mot thiet bi cu the.  
Mot `device` thuoc ve mot `hub` thong qua `hub_id`, va bang `ir_hubs` phia tren quan ly tinh trang online, thong tin ket noi MQTT, cung nhu heartbeat thong qua `last_seen`.  
Khi nhin sang ben trai, bang `device_commands` chua bo lenh thuc thi cua tung thiet bi. Nguon lenh co the den tu preset ban dau hoac duoc hoc truc tiep tu remote that, nhung sau cung deu duoc quy ve cung mot cau truc lenh de backend gui xuong ESP32.  
O phia duoi trung tam, `device_button_map` dong vai tro cau noi giua giao dien va du lieu lenh. Co nghia la nut tren app khong buoc hard-code theo protocol, ma chi can map toi `command_key`, giup he thong de bao tri va de thay doi UI.  
Ben phai la khoi `presets`, dung de luu cac mau thiet bi theo type-brand-model. Moi preset co nhieu dong lenh trong `preset_commands`; khi tao thiet bi tu preset, backend se copy lenh can thiet sang `device_commands` cua thiet bi do.  
Nhu vay, mo hinh vua toi uu cho khoi tao nhanh bang preset, vua ho tro hoc lenh thuc te, dong thoi giu duoc kien truc ro rang va mo rong tot cho cac tinh nang nhu voice map, auto map, va ACK tracking.
