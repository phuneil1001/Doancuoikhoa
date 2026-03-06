# ERD chi tiet he thong SmartIR (ke bang tung khoi)

## 1) ERD tong the (detailed)

```mermaid
erDiagram
    ir_hubs ||--o{ devices : "hub_id (logic FK)"
    devices }o--|| presets : "preset_id (logic FK, optional)"
    presets ||--o{ preset_commands : "preset_id (logic FK)"
    devices ||--o{ device_commands : "device_id (logic FK)"
    devices ||--o{ device_button_map : "device_id (logic FK)"
    devices ||--o{ learn_result : "device_id (logic FK)"
    ir_hubs ||--o{ learn_requests : "hub_id (logic FK)"
    devices ||--o{ learn_requests : "device_id (logic FK)"
    ir_hubs ||--o{ fullstate_auto_map : "hub_id (logic FK)"
    presets ||--o{ fullstate_auto_map : "matched_preset_id (optional)"
    ir_hubs ||--o{ ack_history : "hub_id (logic FK)"
    ir_hubs ||--o| voice_map : "hub_id (1-1 theo PK)"
    devices ||--o{ voice_map : "device_id (logic FK)"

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
        INTEGER preset_id
        TEXT hub_id
        INTEGER last_seen
        TEXT status_payload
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
        INTEGER preset_id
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

    device_commands {
        INTEGER id PK
        TEXT device_id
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
        TEXT device_id PK
        TEXT button_key PK
        TEXT command_key
    }

    button_templates {
        TEXT type PK
        TEXT button_key PK
        TEXT label_vi
        TEXT grp
        INTEGER order_index
    }

    ack {
        TEXT device_id PK
        TEXT payload
        INTEGER updated_at
    }

    ack_history {
        TEXT hub_id PK
        TEXT request_id PK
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
        TEXT device_id
        TEXT command_key PK
        TEXT request_id
        INTEGER updated_at
    }

    fullstate_auto_map {
        TEXT hub_id PK
        TEXT request_id PK
        TEXT map_type
        TEXT command_key
        TEXT status
        TEXT protocol
        INTEGER bits
        TEXT payload
        INTEGER matched_preset_id
        TEXT matched_model
        INTEGER matched_score
        TEXT candidates_json
        TEXT error
        INTEGER updated_at
    }

    voice_map {
        TEXT hub_id PK
        TEXT device_id
        TEXT voice_on_key
        TEXT voice_off_key
        INTEGER updated_at
    }
```

## 2) Ke bang tung khoi (block-by-block)

### Block 01 - `ir_hubs`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| hub_id | TEXT | PK | No |  | ID hub |
| name | TEXT |  | No |  | Ten hub |
| mqtt_topic | TEXT |  | No |  | Topic dang ky |
| last_seen | INTEGER |  | Yes |  | Unix time lan online cuoi |
| status_payload | TEXT |  | No |  | JSON status tele |
| added | INTEGER |  | Yes | 0 | Danh dau hub da duoc them |

### Block 02 - `devices`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| device_id | TEXT | PK | No |  | ID thiet bi |
| name | TEXT |  | No |  | Ten thiet bi |
| type | TEXT |  | No |  | Loai (ac/tv/fan/...) |
| room | TEXT |  | No |  | Phong |
| preset_id | INTEGER | logic FK -> presets.id | No |  | Preset khoi tao ban dau |
| hub_id | TEXT | logic FK -> ir_hubs.hub_id | No |  | Hub dieu khien |
| last_seen | INTEGER |  | Yes |  | Unix time cap nhat cuoi |
| status_payload | TEXT |  | No |  | JSON status |

### Block 03 - `presets`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| id | INTEGER | PK | No |  | ID preset |
| type | TEXT |  | Yes |  | Loai thiet bi |
| brand | TEXT |  | No |  | Hang |
| model | TEXT |  | No |  | Model |
| display_name | TEXT |  | No |  | Ten hien thi |
| layout_version | TEXT |  | No |  | Version UI/layout |

### Block 04 - `preset_commands`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| id | INTEGER | PK | No |  | ID dong lenh |
| preset_id | INTEGER | logic FK -> presets.id | Yes |  | Thuoc preset nao |
| button_key | TEXT | UNIQUE(preset_id, button_key) | Yes |  | Khoa nut |
| label_vi | TEXT |  | No |  | Nhan hien thi |
| ir_format | TEXT |  | Yes |  | `raw` hoac `protocol` |
| protocol | TEXT |  | No |  | Protocol IR |
| nbits | INTEGER |  | No |  | So bit |
| address | INTEGER |  | No |  | Address protocol |
| command | INTEGER |  | No |  | Command protocol |
| value | INTEGER |  | No |  | Value protocol |
| raw_data_json | TEXT |  | No |  | Mang raw IR (JSON) |
| state_hex | TEXT |  | No |  | Full-state hex |
| freq_khz | INTEGER |  | No |  | Tan so IR |
| repeat | INTEGER |  | No |  | So lan lap |
| mode | TEXT |  | No |  | Mode AC |
| temp | INTEGER |  | No |  | Nhiet do AC |
| fan | TEXT |  | No |  | Toc do quat AC |
| extra_json | TEXT |  | No |  | Thuoc tinh bo sung |

### Block 05 - `device_commands`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| id | INTEGER | PK | No |  | ID dong lenh |
| device_id | TEXT | logic FK -> devices.device_id | Yes |  | Thuoc thiet bi nao |
| command_key | TEXT | UNIQUE(device_id, command_key) | Yes |  | Ten lenh |
| source | TEXT |  | Yes |  | `preset`/`learned` |
| ir_format | TEXT |  | Yes |  | `raw` hoac `protocol` |
| protocol | TEXT |  | No |  | Protocol IR |
| nbits | INTEGER |  | No |  | So bit |
| address | INTEGER |  | No |  | Address |
| command | INTEGER |  | No |  | Command |
| value | INTEGER |  | No |  | Value |
| raw_data_json | TEXT |  | No |  | Mang raw IR |
| state_hex | TEXT |  | No |  | Full-state hex |
| freq_khz | INTEGER |  | No |  | Tan so IR |
| repeat | INTEGER |  | No |  | So lan lap |
| mode | TEXT |  | No |  | Mode AC |
| temp | INTEGER |  | No |  | Nhiet do |
| fan | TEXT |  | No |  | Toc do quat |
| extra_json | TEXT |  | No |  | Du lieu bo sung |
| updated_at | INTEGER |  | Yes |  | Unix time update |

### Block 06 - `device_button_map`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| device_id | TEXT | PK(1), logic FK -> devices.device_id | Yes |  | ID thiet bi |
| button_key | TEXT | PK(2) | Yes |  | Nut tren UI |
| command_key | TEXT | logic FK -> device_commands.command_key (kem device_id) | Yes |  | Lenh duoc map |

### Block 07 - `button_templates`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| type | TEXT | PK(1) | Yes |  | Loai thiet bi |
| button_key | TEXT | PK(2) | Yes |  | Khoa nut |
| label_vi | TEXT |  | No |  | Nhan nut |
| grp | TEXT |  | No |  | Nhom UI |
| order_index | INTEGER |  | No |  | Thu tu hien thi |

### Block 08 - `ack`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| device_id | TEXT | PK | No |  | Ban ghi ACK moi nhat theo device/hub |
| payload | TEXT |  | Yes |  | JSON ACK |
| updated_at | INTEGER |  | Yes |  | Unix time ACK |

### Block 09 - `ack_history`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| hub_id | TEXT | PK(1), logic FK -> ir_hubs.hub_id | Yes |  | Hub ID |
| request_id | TEXT | PK(2) | Yes |  | Request ID |
| payload | TEXT |  | Yes |  | JSON ACK theo request |
| updated_at | INTEGER |  | Yes |  | Unix time |

### Block 10 - `learn_result`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| device_id | TEXT | PK(1), logic FK -> devices.device_id | Yes |  | Device ID |
| command_key | TEXT | PK(2) | Yes |  | Lenh da hoc |
| payload | TEXT |  | Yes |  | JSON ket qua hoc |
| updated_at | INTEGER |  | Yes |  | Unix time |

### Block 11 - `learn_requests`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| hub_id | TEXT | PK(1), logic FK -> ir_hubs.hub_id | Yes |  | Hub ID |
| device_id | TEXT | logic FK -> devices.device_id | Yes |  | Device dang hoc |
| command_key | TEXT | PK(2) | Yes |  | Lenh can hoc |
| request_id | TEXT |  | No |  | Request ID |
| updated_at | INTEGER |  | Yes |  | Unix time |

### Block 12 - `fullstate_auto_map`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| hub_id | TEXT | PK(1), logic FK -> ir_hubs.hub_id | Yes |  | Hub ID |
| request_id | TEXT | PK(2) | Yes |  | Request auto map |
| map_type | TEXT |  | Yes | 'ac' | Kieu map (`ac`/`tv`) |
| command_key | TEXT |  | Yes |  | Lenh map |
| status | TEXT |  | Yes |  | waiting/matched/not_found/... |
| protocol | TEXT |  | No |  | Protocol detect duoc |
| bits | INTEGER |  | No |  | So bit detect duoc |
| payload | TEXT |  | No |  | Payload learn_result |
| matched_preset_id | INTEGER | logic FK -> presets.id | No |  | Preset khop |
| matched_model | TEXT |  | No |  | Model khop |
| matched_score | INTEGER |  | No |  | Diem khop |
| candidates_json | TEXT |  | No |  | Danh sach ung vien |
| error | TEXT |  | No |  | Loi neu co |
| updated_at | INTEGER |  | Yes |  | Unix time |

### Block 13 - `voice_map`

| column | type | key | not_null | default | mo ta |
|---|---|---|---|---|---|
| hub_id | TEXT | PK, logic FK -> ir_hubs.hub_id | No |  | 1 hub -> 1 voice map |
| device_id | TEXT | logic FK -> devices.device_id | Yes |  | Device duoc map voice |
| voice_on_key | TEXT | logic FK -> device_commands.command_key | Yes |  | Lenh bat |
| voice_off_key | TEXT | logic FK -> device_commands.command_key | Yes |  | Lenh tat |
| updated_at | INTEGER |  | Yes |  | Unix time |

## 3) Ghi chu quan trong

- Schema hien tai khong khai bao `FOREIGN KEY` vat ly trong SQLite.
- Quan he FK trong tai lieu la **logic FK** (duoc dam bao boi API + query join).
- Neu ban muon, co the tao them ban "ERD chuan hoa FK vat ly" de dung cho migration sau nay.
