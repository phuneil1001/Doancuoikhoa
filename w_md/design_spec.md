# Thiet ke UI + User Flow + Preset (Smart IR)

## 1) Tong quan & thuc the
- Smart IR hub (ESP32)
- Thiet bi dieu khien: Quat / AC / TV
- Preset (co san) va Learned (hoc lenh)

---

## 2) User Flow (high-level)
**Luong dieu huong**
- Home -> Hub -> Them thiet bi -> Dieu khien

**Home**
- Danh sach hub (online/offline)
- Moi hub quan ly danh sach thiet bi dieu khien ben trong
- Icon setting o goc (cai IP Flask server)
- Nut "Them Smart IR"

**Chi tiet Hub**
- Xem danh sach thiet bi thuoc hub
- Them thiet bi trong hub dang chon
- Trang thai hub (online/offline, last_seen)

**Them Smart IR**
- Quet tu MQTT broker hoac nhap tay thong tin hub
- Sau khi them Smart IR -> chuyen sang "Them thiet bi"

**Them thiet bi**
- Nguon them: Quet tu DB hoac MQTT broker
- Chia 2 nhanh:
  - A) Danh sach thiet bi co san (preset)
  - B) Thiet bi khac (can hoc lenh)
- Thiet bi duoc tao se thuoc hub dang chon

**Dieu khien**
- Layout theo loai thiet bi (Quat / AC / TV)

**Hoc lenh**
- Gan lenh cho nut (mapping)
- Danh sach lenh da hoc

---

## 3) Man hinh
### Home
- Hien thi danh sach hub; nhan vao hub de quan ly thiet bi ben trong
- Trang thai online/offline dua vao last_seen
- Icon setting: cai IP Flask server

### Thanh duoi (mini panel)
- Hien thi MQTT setting (broker, user/pass neu co)
- Xem log MQTT (ket noi, subscribe, publish, loi)
- Co the mo rong / thu gon

### Hub (chi tiet)
- Thong tin hub + trang thai online/offline
- Danh sach thiet bi trong hub
- Nut "Them thiet bi" (vao flow Them thiet bi)
- Hanh dong: doi ten hub, xoa hub, go thiet bi

### Them Smart IR
- Quet hub tu MQTT broker
- Tuy chon nhap tay (hub_id / mqtt_topic)
- Chon hub de them vao he thong

### Them thiet bi
#### A) Thiet bi co san (preset)
- Hien thi danh sach preset tu DB (vi du: "Midea Quat", "Daikin AC", "Sony TV")
- Khi chon -> tu gan commandKey theo template
- Dung ngay, khong can hoc

#### B) Thiet bi khac (can hoc lenh)
- Chon loai: Quat / AC / TV
- Tao thiet bi moi + mo giao dien hoc lenh
- Cac nut trong giao dien se co trang thai "Chua gan"

### Hoc lenh
- Nhan nut can hoc -> goi learn_start
- Cho ket qua -> luu DB -> cap nhat trang thai nut

---

## 4) Template UI (theo thu tu)
### A. Quat (Fan UI)
- Icon quat lon o giua
- 6 nut chinh: Nguon, Che do, Toc do +/-, Hen gio, Chuyen, Them
- Layout grid, nut lon, bo tron

### B. Dieu hoa (AC UI)
- Hien thi nhiet do lon (25C)
- Dong trang thai: Che do, Toc do quat, Huong
- Nut: Nguon, Xoay
- Thanh tang/giam nhiet
- Mode selector (Tu dong, Mat, Nong, Kho, Quat)
- Hang nut phu: Ngu, Hen gio, Huong, Toc do quat, Them

### C. TV (TV UI)
- Power, Mute (tren cung)
- D-Pad lon (OK + len/xuong/trai/phai)
- Volume +/-
- Channel +/-
- Cac nut: Menu, Home, Back, Keyboard, Apps

---

## 5) Luong chuan
### a) Gui lenh
- App -> /api/send -> MQTT /cmd/send -> ESP32 -> /tele/ack -> Flask -> App poll

### b) Hoc lenh
- App -> /api/learn_start -> MQTT -> ESP32 -> /tele/learn_result -> Flask luu DB -> App poll

### c) Gui lai lenh da hoc
- App -> /api/send_learned -> Flask doc DB -> /cmd/send_raw -> ESP32 -> ACK

### d) Online/Offline
- ESP32 -> /tele/status (heartbeat) -> Flask cap nhat last_seen -> App GET /api/devices

---

## 5.1) Mo ta he thong theo cac buoc (end-to-end)
Muc tieu: mo ta "tu luc cap nguon den luc dieu khien" theo thu tu thuc thi (Firmware -> MQTT/Server -> App).

### Buoc 0) Boot + khoi tao (ESP32-S3)
- Doc NVS / ConfigManager: `device_id`, thong tin broker (neu co)
- Khoi tao NetworkService, MqttService, IrService, OtaService
- Tao cac FreeRTOS task (NetTask, IrTxTask, IrLearnTask, OtaTask, SystemTask)

**Code tham chieu (setup + task creation)**
- `Firmware/src/main.cpp:434-477`

```cpp
void setup() {
  Serial.begin(115200);

  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  configManager.begin();

  String autoDeviceId = configManager.getDeviceId();
  if (DEVICE_ID[0] != '\0') {
    configManager.setDeviceId(DEVICE_ID);
    autoDeviceId = DEVICE_ID;
  }

  configManager.setMqttConfig(MQTT_HOST, MQTT_PORT, MQTT_USER, MQTT_PASS);

  mqttService.setDeviceId(autoDeviceId);

  cmdQueue = xQueueCreate(CMD_QUEUE_SIZE, sizeof(CommandMsg));
  learnMutex = xSemaphoreCreateMutex();

  mqttService.setCommandQueue(cmdQueue);
  mqttService.setLearningState(&learnState, learnRequestId, learnCommandKey, learnMutex);

  otaService.begin(&mqttService, LED_PIN);
  mqttService.setOtaService(&otaService);

  irSend.begin();
  networkService.begin();

  xTaskCreatePinnedToCore(NetTask, "NetTask", 8192, NULL, 1, NULL, 0);
  xTaskCreatePinnedToCore(IrTxTask, "IrTxTask", 4096, NULL, 2, NULL, 1);
  xTaskCreatePinnedToCore(IrLearnTask, "IrLearnTask", 6144, NULL, 1, NULL, 1);
  xTaskCreatePinnedToCore(SystemTask, "SystemTask", 4096, NULL, 1, NULL, 0);
  xTaskCreatePinnedToCore(OtaTask, "OtaTask", 8192, NULL, 1, NULL, 0);
}
```

### Buoc 1) Cau hinh WiFi (onboarding)
- Neu da co WiFi credentials trong NVS: thu ket noi WiFi ngay.
- Neu chua co (lan dau / sau khi reset):
  - Bat AP onboarding: `SmartIR_<device_id>` (mat khau mac dinh: `12345678`)
  - Nguoi dung ket noi vao AP, mo captive portal (thuong `192.168.4.1`) de nhap SSID + password WiFi nha.
  - Luu credentials vao NVS va reboot (hoac reconnect) de vao che do RUNNING.
- Neu ket noi that bai (timeout / sai password): quay lai onboarding (hoac reboot de chay lai autoConnect).

**WiFi reset**
- Nhan giu nut reset ~5s (theo so do `network_services.md`: GPIO47; neu phan cung dung GPIO16 thi can dong bo lai) -> `WiFiManager.resetSettings()` -> reboot -> quay lai Buoc 1.
- Chi tiet NetworkService/Reset xem them: `network_services.md`.

**Code tham chieu (NetworkService onboarding + reset)**
- `Firmware/src/NetworkService.cpp:8-75`

```cpp
void NetworkService::begin() {
  pinMode(RESET_BUTTON_PIN, INPUT_PULLUP);
  String id = _config->getDeviceId();
  WiFiManager wm;
  if (!wm.autoConnect(("SmartIR_" + id).c_str(), "12345678")) {
    ESP.restart();
  }
}

void NetworkService::checkResetButton() {
  // FSM thuc hien: giu 5s -> resetSettings() -> ESP.restart()
}

void NetworkService::resetWiFiSettings() {
  WiFiManager wm;
  wm.resetSettings();
  ESP.restart();
}
```

### Buoc 2) Ket noi MQTT (sau khi WiFi OK)
- Tao ket noi MQTT/TLS toi broker (HiveMQ, port 8883).
- Subscribe cac topic lenh: `smartir/{hubId}/cmd/*` (send, send_raw, learn_start/stop, ota).
- Publish trang thai/heartbeat: `smartir/{hubId}/tele/status` (dung cho online/offline).

**Code tham chieu (MQTT connect/subscribe/loop)**
- `Firmware/src/MqttService.cpp:91` (reconnect + connect)
- `Firmware/src/MqttService.cpp:154` (subscribe `cmd/*`)
- `Firmware/src/MqttService.cpp:462` (loop duy tri ket noi)

```cpp
// Firmware/src/MqttService.cpp:91 (rut gon)
void MqttService::reconnect() {
  String ip = _config->getMqttServer();
  int port = _config->getMqttPort();
  if (ip == "") return;

  if (_client && !_client->connected()) {
    uint64_t chipid = ESP.getEfuseMac();
    String chipIdStr = String((uint16_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX);
    String clientId = "ESP32-" + chipIdStr;

    String mqttUser = _config->getMqttUser();
    String mqttPass = _config->getMqttPass();
    bool connected = (mqttUser.length() > 0 && mqttPass.length() > 0)
      ? _client->connect(clientId.c_str(), mqttUser.c_str(), mqttPass.c_str())
      : _client->connect(clientId.c_str());

    if (connected) {
      String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
      _client->subscribe(("smartir/" + deviceId + "/cmd/send").c_str());
      _client->subscribe(("smartir/" + deviceId + "/cmd/learn_start").c_str());
      _client->subscribe(("smartir/" + deviceId + "/cmd/learn_stop").c_str());
      _client->subscribe(("smartir/" + deviceId + "/cmd/send_raw").c_str());
      _client->subscribe(("smartir/" + deviceId + "/cmd/ota").c_str());
    }
  }
}
```

```cpp
// Firmware/src/MqttService.cpp:462
void MqttService::loop() {
  if (!_client || !_client->connected()) reconnect();
  _client->loop(); // PubSubClient loop (process RX)
}
```

### Buoc 3) RUNNING - dieu khien IR (luong chinh)
- App goi REST: `/api/send` (hoac `/api/send_button`) -> Flask publish `cmd/send`.
- ESP32 nhan lenh -> IrService phat IR -> publish `tele/ack`.
- Flask luu/relay ACK -> App poll `/api/ack` de cap nhat UI.

**Code tham chieu (cmd/send -> queue -> IR send -> ACK)**
- `Firmware/src/MqttService.cpp:205` (nhan `/cmd/send` va day vao queue)
- `Firmware/src/main.cpp:80` (IrTxTask nhan queue va phat IR)
- `Firmware/src/main.cpp:226` (publish ACK)
- `Firmware/src/MqttService.cpp:485` (publish `tele/ack`)

```cpp
// Firmware/src/MqttService.cpp:205 (rut gon)
if (topicStr.endsWith("/cmd/send")) {
  CommandMsg cmd = {};
  strncpy(cmd.requestId, (const char*)doc["requestId"] | "", sizeof(cmd.requestId) - 1);
  strncpy(cmd.commandKey, (const char*)doc["commandKey"] | "", sizeof(cmd.commandKey) - 1);
  cmd.ts = doc["ts"] | 0;
  // (optional) parse protocol/value/nbits -> cmd.hasProtocol = true
  if (xQueueSend(_cmdQueue, &cmd, 0) != pdTRUE) {
    publishAck(cmd.requestId, false, "Queue đầy", cmd.ts);
  }
}
```

```cpp
// Firmware/src/main.cpp:80 + :226 (rut gon)
if (xQueueReceive(cmdQueue, &cmd, portMAX_DELAY) == pdTRUE) {
  bool ok = false; const char* error = nullptr;
  // ... irSend.sendNEC/... hoac irSend.sendRaw(...)
  mqttService.publishAck(cmd.requestId, ok, error, (uint32_t)(millis() / 1000));
}
```

### Buoc 4) LEARNING - hoc lenh IR (khi can)
- App goi `/api/learn_start` -> Flask publish `cmd/learn_start`.
- ESP32 chuyen trang thai sang LEARNING, bat IR RX de thu tin hieu.
- Co ket qua -> publish `tele/learn_result` -> Flask luu DB -> App poll `/api/learn_result`.
- Ket thuc hoc: App goi `/api/learn_stop` (neu can) -> ESP32 quay lai RUNNING.

**Code tham chieu (learn_start/stop + IrLearnTask + learn_result)**
- `Firmware/src/MqttService.cpp:403` (nhan `/cmd/learn_start` -> set `learnState=WAITING`)
- `Firmware/src/MqttService.cpp:433` (nhan `/cmd/learn_stop` -> set `learnState=CANCELLED`)
- `Firmware/src/main.cpp:236` (IrLearnTask FSM: WAITING/RECEIVED/TIMEOUT/CANCELLED)
- `Firmware/src/main.cpp:289` (publish `tele/learn_result`)
- `Firmware/src/MqttService.cpp:530` (publish `tele/learn_result`)

```cpp
// Firmware/src/MqttService.cpp:403 (rut gon)
else if (topicStr.endsWith("/cmd/learn_start")) {
  if (_learnMutex) xSemaphoreTake(_learnMutex, portMAX_DELAY);
  strncpy(_learnRequestId, (const char*)doc["requestId"] | "", 39);
  strncpy(_learnCommandKey, (const char*)doc["commandKey"] | "", 63);
  if (_learnMutex) xSemaphoreGive(_learnMutex);
  *_learnState = LearnState::WAITING;
}
```

```cpp
// Firmware/src/main.cpp:246 + :289 (rut gon)
case LearnState::WAITING:
  irRecv.enableIRIn();
  if (irRecv.decode(&irResults)) learnState = LearnState::RECEIVED;
  break;
case LearnState::RECEIVED: {
  std::vector<uint16_t> rawData;
  // ... fill rawData from irResults.rawbuf ...
  mqttService.publishLearnResult(reqId, cmdKey, typeToString(irResults.decode_type).c_str(),
                                 irResults.bits, &rawData);
  learnState = LearnState::LEARN_DISABLED;
  break;
}
```

### Buoc 5) OTA - cap nhat firmware
- App goi `/api/ota/start` -> Flask publish `cmd/ota` (url + md5).
- ESP32 download firmware qua HTTP, verify (md5), ghi flash, reboot.
- ESP32 publish `tele/ota_ack` va `tele/status` sau reboot.

### Buoc 6) Heartbeat + Online/Offline
- ESP32 gui `tele/status` dinh ky (~10s).
- Flask cap nhat `last_seen`; App GET `/api/devices` de hien thi online/offline.

---

## 6) Schema ho tro preset + hoc lenh
**ir_hubs**
- hub_id
- name
- mqtt_topic
- last_seen
- status

**presets**
- preset_id
- name
- type (fan/ac/tv)
- commands (map button -> commandKey)
- raw_data (lenh raw san)

**devices**
- device_id
- name
- type
- hub_id (bat buoc)
- preset_id (nullable)
- origin (preset/custom)

**commands**
- device_id
- commandKey
- name
- protocol
- freq
- repeat
- learned_at
- raw_data

---
