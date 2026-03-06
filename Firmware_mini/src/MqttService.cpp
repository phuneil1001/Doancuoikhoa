#include "MqttService.h"
#include "OtaService.h"
#include <Arduino.h>
#include <IRutils.h>
#include <climits>
#include <cstring>
#include <cstdlib>

// ================== Biến toàn cục ==================
// Con trỏ toàn cục để callback MQTT có thể truy cập instance MqttService
static MqttService *g_mqttService = nullptr;

// Callback toàn cục cho MQTT (không sử dụng trực tiếp, dùng lambda thay thế)
void globalMqttCallback(char *topic, byte *payload, unsigned int length) {
  if (g_mqttService) {
    // Có thể gọi g_mqttService->mqttCallback() ở đây nếu cần
  }
}

namespace {
uint16_t readRepeat(const JsonDocument &doc) {
  if (!doc["repeat"].isNull()) return doc["repeat"].as<uint16_t>();
  if (!doc["repeats"].isNull()) return doc["repeats"].as<uint16_t>();
  return 0;
}

uint16_t clampRepeat(const uint16_t repeat) {
  return repeat > 20 ? 20 : repeat;
}

uint16_t clampFreqKhz(const uint16_t freqKhz) {
  return (freqKhz < 20 || freqKhz > 80) ? 38 : freqKhz;
}

bool parseBoolLike(const JsonVariantConst value, const bool fallback = false) {
  if (value.isNull()) return fallback;
  if (value.is<bool>()) return value.as<bool>();
  if (value.is<int>()) return value.as<int>() != 0;

  const char *raw = value.as<const char *>();
  if (!raw) return fallback;
  String text(raw);
  text.trim();
  text.toLowerCase();
  if (text == "1" || text == "true" || text == "on" || text == "yes" ||
      text == "enable" || text == "enabled") {
    return true;
  }
  if (text == "0" || text == "false" || text == "off" || text == "no" ||
      text == "disable" || text == "disabled") {
    return false;
  }
  return fallback;
}

bool parseBoolToken(const JsonVariantConst value, bool *result) {
  if (!result || value.isNull()) return false;
  if (value.is<bool>()) {
    *result = value.as<bool>();
    return true;
  }
  if (value.is<int>()) {
    const int numeric = value.as<int>();
    if (numeric == 0 || numeric == 1) {
      *result = numeric == 1;
      return true;
    }
    return false;
  }
  const char *raw = value.as<const char *>();
  if (!raw) return false;
  String text(raw);
  text.trim();
  text.toLowerCase();
  if (text == "1" || text == "true" || text == "on" || text == "yes" ||
      text == "enable" || text == "enabled") {
    *result = true;
    return true;
  }
  if (text == "0" || text == "false" || text == "off" || text == "no" ||
      text == "disable" || text == "disabled") {
    *result = false;
    return true;
  }
  return false;
}

bool parseIntLike(const JsonVariantConst value, int32_t *result) {
  if (!result || value.isNull()) return false;
  if (value.is<int32_t>()) {
    *result = value.as<int32_t>();
    return true;
  }
  if (value.is<uint32_t>()) {
    *result = static_cast<int32_t>(value.as<uint32_t>());
    return true;
  }
  if (value.is<int64_t>()) {
    *result = static_cast<int32_t>(value.as<int64_t>());
    return true;
  }
  if (value.is<uint64_t>()) {
    *result = static_cast<int32_t>(value.as<uint64_t>());
    return true;
  }
  if (value.is<float>() || value.is<double>()) {
    *result = static_cast<int32_t>(value.as<double>());
    return true;
  }

  const char *raw = value.as<const char *>();
  if (!raw) return false;

  String text(raw);
  text.trim();
  if (text.length() == 0) return false;

  char *end = nullptr;
  const long parsed = strtol(text.c_str(), &end, 0);
  if (end == text.c_str() || (end && *end != '\0')) return false;
  *result = static_cast<int32_t>(parsed);
  return true;
}

int16_t clampToInt16(const int32_t value) {
  if (value > INT16_MAX) return INT16_MAX;
  if (value < INT16_MIN) return INT16_MIN;
  return static_cast<int16_t>(value);
}

const char *readStringField(const JsonDocument &doc, const char *fieldA,
                            const char *fieldB = nullptr) {
  if (fieldA != nullptr && !doc[fieldA].isNull()) {
    return doc[fieldA].as<const char *>();
  }
  if (fieldB != nullptr && !doc[fieldB].isNull()) {
    return doc[fieldB].as<const char *>();
  }
  return "";
}
}  // namespace

// ================== Constructor ==================
// Khởi tạo MqttService với ConfigManager để lấy cấu hình MQTT
MqttService::MqttService(ConfigManager *config) {
  _config = config;           // Lưu con trỏ ConfigManager
  _client = nullptr;          // Client MQTT chưa khởi tạo
  g_mqttService = this;       // Gán instance toàn cục
  _currentPort = 0;           // Port hiện tại chưa xác định
  _clientMutex = xSemaphoreCreateMutex();  // Tạo mutex để bảo vệ truy cập MQTT client (thread-safe)
  _pendingAckQueue = xQueueCreate(12, sizeof(PendingAckMsg));
}

// ================== Khởi tạo kết nối MQTT ==================
// Đọc cấu hình từ ConfigManager và tạo PubSubClient phù hợp
void MqttService::begin() {
  String ip = _config->getMqttServer();   // Lấy địa chỉ MQTT broker
  int port = _config->getMqttPort();      // Lấy port MQTT

  if (ip != "") {
    _currentIp = ip;
    _currentPort = port;
    
    // Nếu port 8883 (TLS/SSL) thì dùng WiFiClientSecure
    // HiveMQ Cloud yêu cầu TLS trên port 8883
    if (port == 8883) {
      _espClientSecure.setInsecure();     // Bỏ qua xác thực certificate (đơn giản hóa)
      if (_client) delete _client;        // Giải phóng client cũ nếu có
      _client = new PubSubClient(_espClientSecure);  // Tạo client với kết nối bảo mật
    } else {
      // Port thường (1883) dùng WiFiClient không bảo mật
      if (_client) delete _client;
      _client = new PubSubClient(_espClient);
    }
    
    _client->setServer(_currentIp.c_str(), port);  // Cấu hình địa chỉ broker
    
    // Đặt callback xử lý tin nhắn MQTT nhận được
    // Dùng lambda để gọi method của class
    _client->setCallback(
        [this](char *topic, uint8_t *payload, unsigned int length) {
          this->mqttCallback(topic, payload, length);
        });
  }
}

// ================== Kiểm tra trạng thái kết nối ==================
// Trả về true nếu đang kết nối với MQTT broker
bool MqttService::isConnected() { return _client && _client->connected(); }

// ================== Setter cho Command Queue ==================
// Đặt queue để nhận lệnh IR từ MQTT và chuyển cho IrTxTask xử lý
void MqttService::setCommandQueue(QueueHandle_t cmdQ) { _cmdQueue = cmdQ; }

// ================== Setter cho Learning State ==================
// Đặt các biến chia sẻ với IrLearnTask để điều khiển chế độ học IR
void MqttService::setLearningState(volatile LearnState *learnState,
                                   char *learnRequestId,
                                   char *learnCommandKey,
                                   SemaphoreHandle_t learnMutex) {
  _learnState = learnState;             // FSM state cho chế độ học
  _learnRequestId = learnRequestId;     // ID request đang học
  _learnCommandKey = learnCommandKey;   // Key lệnh đang học (vd: "power", "vol_up")
  _learnMutex = learnMutex;             // Mutex bảo vệ các biến trên
}

// ================== Setter cho Device ID ==================
// Đặt ID thiết bị dùng trong topic MQTT (smartir/<deviceId>/...)
void MqttService::setDeviceId(const String &deviceId) { _deviceId = deviceId; }

// ================== Setter cho OTA Service ==================
void MqttService::setOtaService(OtaService* otaService) {
  _otaService = otaService;
}

// ================== Kết nối lại MQTT ==================
// Tự động kết nối lại khi mất kết nối hoặc cấu hình thay đổi
void MqttService::reconnect() {
  String ip = _config->getMqttServer();
  int port = _config->getMqttPort();
  
  if (ip == "")
    return;  // Không có cấu hình thì thoát

  // Kiểm tra nếu IP hoặc port thay đổi thì tạo lại client
  if (ip != _currentIp || port != _currentPort) {
    _currentIp = ip;
    _currentPort = port;
    
    // Tạo lại client phù hợp với port (TLS hoặc không TLS)
    if (port == 8883) {
      _espClientSecure.setInsecure();
      if (_client) delete _client;
      _client = new PubSubClient(_espClientSecure);
    } else {
      if (_client) delete _client;
      _client = new PubSubClient(_espClient);
    }
    
    _client->setServer(_currentIp.c_str(), port);
    _client->setCallback(
        [this](char *topic, uint8_t *payload, unsigned int length) {
          this->mqttCallback(topic, payload, length);
        });
  }

  // Nếu chưa kết nối thì thực hiện kết nối
  if (_client && !_client->connected()) {
    const unsigned long now = millis();
    const bool shouldLogReconnect =
        (_lastReconnectLogMs == 0) ||
        (now - _lastReconnectLogMs >= _reconnectLogIntervalMs);

    // Tạo Client ID duy nhất từ MAC address của ESP32
    uint64_t chipid = ESP.getEfuseMac();
    String chipIdStr =
        String((uint16_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX);
    String clientId = "ESP32-" + chipIdStr;
    
    // Lấy thông tin xác thực từ config
    String mqttUser = _config->getMqttUser();
    String mqttPass = _config->getMqttPass();
    
    bool connected = false;
    
    // Kết nối với hoặc không có xác thực
    if (mqttUser.length() > 0 && mqttPass.length() > 0) {
      // Kết nối có username/password (HiveMQ Cloud yêu cầu)
      connected = _client->connect(clientId.c_str(), mqttUser.c_str(), mqttPass.c_str());
    } else {
      // Kết nối không xác thực (broker local)
      connected = _client->connect(clientId.c_str());
    }
    
    if (connected) {
      _lastReconnectLogMs = 0;
      Serial.println("MQTT connected.");
      
      // Lấy Device ID để subscribe các topic lệnh
      String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
      
      // Subscribe các topic lệnh từ server
      String subSend = "smartir/" + deviceId + "/cmd/send";           // Gửi IR theo protocol
      String subLearnStart = "smartir/" + deviceId + "/cmd/learn_start";  // Bắt đầu học IR
      String subLearnStop = "smartir/" + deviceId + "/cmd/learn_stop";    // Dừng học IR
      String subSendRaw = "smartir/" + deviceId + "/cmd/send_raw";        // Gửi IR raw data
      String subOta = "smartir/" + deviceId + "/cmd/ota";                 // OTA update

      _client->subscribe(subSend.c_str());
      _client->subscribe(subLearnStart.c_str());
      _client->subscribe(subLearnStop.c_str());
      _client->subscribe(subSendRaw.c_str());
      _client->subscribe(subOta.c_str());
      
      Serial.println("MQTT subscribed to command topics (including OTA).");
    } else {
      // In lỗi theo chu kỳ để tránh spam serial khi broker đang down.
      if (shouldLogReconnect) {
        Serial.print("MQTT reconnect failed (");
        Serial.print(_currentIp);
        Serial.print(":");
        Serial.print(_currentPort);
        Serial.print("), state=");
        Serial.println(_client->state());
        _lastReconnectLogMs = now;
      }
    }
  }
}

// ================== Callback xử lý tin nhắn MQTT ==================
// Được gọi mỗi khi nhận tin nhắn từ các topic đã subscribe
void MqttService::mqttCallback(char *topic, byte *payload,
                               unsigned int length) {
  // Chuyển payload bytes thành String
  String message;
  for (unsigned int i = 0; i < length; i++)
    message += (char)payload[i];

  // In debug thông tin nhận được
  Serial.print("MQTT RX topic: ");
  Serial.println(topic);
  Serial.print("MQTT RX payload: ");
  Serial.println(message);

  // Parse JSON payload
  DynamicJsonDocument doc(8192);  // Buffer 8KB cho JSON lớn (raw data có thể dài)
  DeserializationError error = deserializeJson(doc, message);
  if (error)
    return;  // Bỏ qua nếu parse lỗi

  String topicStr(topic);

  // ========== Xử lý lệnh gửi IR theo protocol ==========
  // Topic: smartir/<deviceId>/cmd/send
  // Payload: {"requestId":"...", "commandKey":"power", "protocol":"NEC", "value":"0x20DF10EF", "nbits":32}
  if (topicStr.endsWith("/cmd/send")) {
    if (!_cmdQueue)
      return;  // Queue chưa được set thì bỏ qua

    // Khởi tạo struct CommandMsg
    CommandMsg cmd = {};
    cmd.isRaw = false;          // Không phải raw data
    cmd.rawData = nullptr;
    cmd.hasProtocol = false;    // Mặc định chưa có protocol
    cmd.type = UNKNOWN;
    cmd.value = 0;
    cmd.nbits = 0;
    cmd.address = 0;
    cmd.command = 0;
    cmd.repeat = 0;
    cmd.freqKhz = 38;
    cmd.hasAcState = false;
    cmd.hasPower = false;
    cmd.powerOn = true;
    cmd.hasModeValue = false;
    cmd.modeValue = 0;
    cmd.hasFanValue = false;
    cmd.fanValue = 0;
    cmd.hasButtonCode = false;
    cmd.buttonCode = 0;
    cmd.hasCmdCode = false;
    cmd.cmdCode = 0;
    cmd.hasDisplayTemp = false;
    cmd.displayTemp = 0;
    cmd.hasHumidity = false;
    cmd.humidity = 0;
    cmd.hasFanSpecial = false;
    cmd.fanSpecial = 0;
    cmd.hasPowerSpecial = false;
    cmd.powerSpecial = 0;
    cmd.hasSpecial = false;
    cmd.special = 0;
    cmd.hasSleepBool = false;
    cmd.sleepOn = false;
    cmd.tempC = 0;
    cmd.mode[0] = '\0';
    cmd.fan[0] = '\0';
    cmd.swingV[0] = '\0';
    cmd.swingH[0] = '\0';
    cmd.quiet = false;
    cmd.turbo = false;
    cmd.econo = false;
    cmd.light = false;
    cmd.filter = false;
    cmd.clean = false;
    cmd.sleepMinutes = -1;
    
    // Lấy các trường cơ bản từ JSON
    const char *req = doc["requestId"] | "";
    const char *key = doc["commandKey"] | "";
    uint32_t ts = doc["ts"] | 0;

    // Copy an toàn vào buffer (tránh buffer overflow)
    strncpy(cmd.requestId, req, sizeof(cmd.requestId) - 1);
    cmd.requestId[sizeof(cmd.requestId) - 1] = '\0';
    strncpy(cmd.commandKey, key, sizeof(cmd.commandKey) - 1);
    cmd.commandKey[sizeof(cmd.commandKey) - 1] = '\0';
    cmd.ts = ts;
    cmd.repeat = clampRepeat(readRepeat(doc));
    cmd.freqKhz = clampFreqKhz(doc["freq_khz"] | 38);

    // Xử lý trường protocol (tùy chọn, dùng cho preset commands)
    const char *protoStr = doc["protocol"] | "";
    if (protoStr && strlen(protoStr) > 0) {
      String p = String(protoStr);
      p.trim();
      p.toUpperCase();
      String compact = p;
      compact.replace("_", "");
      compact.replace("-", "");
      compact.replace(" ", "");

      cmd.type = strToDecodeType(p.c_str());
      if (cmd.type == UNKNOWN) {
        if (p == "DAIKIN_AC" || compact == "DAIKINAC") {
          cmd.type = DAIKIN;
        } else if (p == "TCL") {
          cmd.type = TCL112AC;
        } else if (p == "KELON168_AC" || p == "KELON168 AC" ||
                   compact == "KELON168AC") {
          cmd.type = KELON168;
        } else if (p == "KELON_AC" || p == "KELON AC" ||
                   compact == "KELONAC") {
          cmd.type = KELON;
        }
      }

      if (cmd.type != UNKNOWN) {
        if (!doc["value"].isNull()) {
          if (doc["value"].is<const char *>()) {
            const char *v = doc["value"];
            cmd.value = strtoull(v, nullptr, 0);
          } else {
            int32_t parsedValue = 0;
            if (parseIntLike(doc["value"], &parsedValue)) {
              cmd.value = static_cast<uint64_t>(parsedValue);
            }
          }
        }
        int32_t numericField = 0;
        if (parseIntLike(doc["nbits"], &numericField) ||
            parseIntLike(doc["bits"], &numericField)) {
          cmd.nbits = static_cast<uint16_t>(numericField);
        }
        if (parseIntLike(doc["address"], &numericField)) {
          cmd.address = static_cast<uint16_t>(numericField);
        }
        if (parseIntLike(doc["command"], &numericField)) {
          cmd.command = static_cast<uint16_t>(numericField);
        }
        cmd.repeat = clampRepeat(readRepeat(doc));
        cmd.freqKhz = clampFreqKhz(doc["freq_khz"] | 38);

        const char *modeStr = readStringField(doc, "mode");
        const char *fanStr = readStringField(doc, "fan");
        const char *swingVStr = readStringField(doc, "swing_v", "swingV");
        const char *swingHStr = readStringField(doc, "swing_h", "swingH");
        if (modeStr && strlen(modeStr) > 0) {
          strncpy(cmd.mode, modeStr, sizeof(cmd.mode) - 1);
          cmd.mode[sizeof(cmd.mode) - 1] = '\0';
          cmd.hasAcState = true;
        }
        if (fanStr && strlen(fanStr) > 0) {
          strncpy(cmd.fan, fanStr, sizeof(cmd.fan) - 1);
          cmd.fan[sizeof(cmd.fan) - 1] = '\0';
          cmd.hasAcState = true;
        }
        if (swingVStr && strlen(swingVStr) > 0) {
          strncpy(cmd.swingV, swingVStr, sizeof(cmd.swingV) - 1);
          cmd.swingV[sizeof(cmd.swingV) - 1] = '\0';
          cmd.hasAcState = true;
        }
        if (swingHStr && strlen(swingHStr) > 0) {
          strncpy(cmd.swingH, swingHStr, sizeof(cmd.swingH) - 1);
          cmd.swingH[sizeof(cmd.swingH) - 1] = '\0';
          cmd.hasAcState = true;
        }

        if (parseIntLike(doc["mode_value"], &numericField)) {
          cmd.hasModeValue = true;
          cmd.modeValue = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["fan_value"], &numericField)) {
          cmd.hasFanValue = true;
          cmd.fanValue = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["button_code"], &numericField)) {
          cmd.hasButtonCode = true;
          cmd.buttonCode = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["cmd_code"], &numericField)) {
          cmd.hasCmdCode = true;
          cmd.cmdCode = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["display_temp"], &numericField)) {
          cmd.hasDisplayTemp = true;
          cmd.displayTemp = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["humidity"], &numericField)) {
          cmd.hasHumidity = true;
          cmd.humidity = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["fan_special"], &numericField)) {
          cmd.hasFanSpecial = true;
          cmd.fanSpecial = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["power_special"], &numericField)) {
          cmd.hasPowerSpecial = true;
          cmd.powerSpecial = clampToInt16(numericField);
          cmd.hasAcState = true;
        }
        if (parseIntLike(doc["special"], &numericField)) {
          cmd.hasSpecial = true;
          cmd.special = clampToInt16(numericField);
          cmd.hasAcState = true;
        }

        if (!doc["power"].isNull()) {
          cmd.hasPower = true;
          cmd.powerOn = parseBoolLike(doc["power"], true);
          cmd.hasAcState = true;
        }

        if (!doc["quiet"].isNull()) {
          cmd.quiet = parseBoolLike(doc["quiet"], false);
          cmd.hasAcState = true;
        }
        if (!doc["turbo"].isNull() || !doc["powerful"].isNull()) {
          cmd.turbo = parseBoolLike(doc["turbo"], false) ||
                      parseBoolLike(doc["powerful"], false);
          cmd.hasAcState = true;
        }
        if (!doc["econo"].isNull() || !doc["eco"].isNull()) {
          cmd.econo = parseBoolLike(doc["econo"], false) ||
                      parseBoolLike(doc["eco"], false);
          cmd.hasAcState = true;
        }
        if (!doc["light"].isNull()) {
          cmd.light = parseBoolLike(doc["light"], false);
          cmd.hasAcState = true;
        }
        if (!doc["filter"].isNull() || !doc["health"].isNull()) {
          cmd.filter = parseBoolLike(doc["filter"], false) ||
                       parseBoolLike(doc["health"], false);
          cmd.hasAcState = true;
        }
        if (!doc["clean"].isNull()) {
          cmd.clean = parseBoolLike(doc["clean"], false);
          cmd.hasAcState = true;
        }

        bool hasSleepMinutes = false;
        if (parseIntLike(doc["sleep_minutes"], &numericField)) {
          cmd.sleepMinutes = clampToInt16(numericField);
          hasSleepMinutes = true;
          cmd.hasAcState = true;
        }
        if (!doc["sleep"].isNull()) {
          bool sleepBool = false;
          if (parseBoolToken(doc["sleep"], &sleepBool)) {
            cmd.hasSleepBool = true;
            cmd.sleepOn = sleepBool;
            cmd.hasAcState = true;
            if (!sleepBool) {
              cmd.sleepMinutes = -1;
            } else if (!hasSleepMinutes && cmd.sleepMinutes < 0) {
              cmd.sleepMinutes = 0;
            }
          } else if (parseIntLike(doc["sleep"], &numericField)) {
            cmd.sleepMinutes = clampToInt16(numericField);
            hasSleepMinutes = true;
            cmd.hasAcState = true;
          }
        }
        if (parseIntLike(doc["temp"], &numericField)) {
          cmd.tempC = clampToInt16(numericField);
          cmd.hasAcState = true;
        }

        cmd.hasProtocol = true;
      }
    }
    // Gửi lệnh vào queue để IrTxTask xử lý
    if (xQueueSend(_cmdQueue, &cmd, 0) != pdTRUE) {
      // Queue đầy thì gửi ACK lỗi (qua queue nội bộ để tránh publish trong callback MQTT)
      queuePendingAck(cmd.requestId, false, "Queue day", cmd.ts);
    }
  }
  // ========== Xử lý lệnh gửi IR raw data ==========
  // Topic: smartir/<deviceId>/cmd/send_raw
  // Payload: {"requestId":"...", "commandKey":"power", "raw_data":[9000,4500,560,...]}
  else if (topicStr.endsWith("/cmd/send_raw")) {
    if (!_cmdQueue)
      return;

    CommandMsg cmd = {};
    cmd.isRaw = true;           // Đánh dấu là raw data
    cmd.rawData = nullptr;
    cmd.hasProtocol = false;
    
    const char *req = doc["requestId"] | "";
    const char *key = doc["commandKey"] | "";
    uint32_t ts = doc["ts"] | 0;

    strncpy(cmd.requestId, req, sizeof(cmd.requestId) - 1);
    cmd.requestId[sizeof(cmd.requestId) - 1] = '\0';
    strncpy(cmd.commandKey, key, sizeof(cmd.commandKey) - 1);
    cmd.commandKey[sizeof(cmd.commandKey) - 1] = '\0';
    cmd.ts = ts;
    cmd.repeat = clampRepeat(readRepeat(doc));
    cmd.freqKhz = clampFreqKhz(doc["freq_khz"] | 38);

    // Parse mảng raw_data từ JSON
    JsonArray rawArr = doc["raw_data"].as<JsonArray>();
    if (rawArr.isNull() || rawArr.size() == 0) {
      // Không có raw_data thì gửi ACK lỗi
      queuePendingAck(cmd.requestId, false, "raw_data empty", cmd.ts);
      return;
    }

    // Tạo vector chứa raw timing data
    // Mỗi phần tử là thời gian (microseconds) của xung HIGH/LOW
    cmd.rawData = new std::vector<uint16_t>();
    cmd.rawData->reserve(rawArr.size());
    for (JsonVariant v : rawArr) {
      cmd.rawData->push_back(v.as<uint16_t>());
    }

    // Gửi vào queue, nếu thất bại thì giải phóng memory
    if (xQueueSend(_cmdQueue, &cmd, 0) != pdTRUE) {
      delete cmd.rawData;
      queuePendingAck(cmd.requestId, false, "Queue day", cmd.ts);
    }
  }
  // ========== Xử lý lệnh bắt đầu học IR ==========
  // Topic: smartir/<deviceId>/cmd/learn_start
  // Payload: {"requestId":"...", "commandKey":"power"}
  else if (topicStr.endsWith("/cmd/learn_start")) {
    if (_learnState) {
      const char *req = doc["requestId"] | "";
      const char *key = doc["commandKey"] | "";
      if (!key || strlen(key) == 0) {
        key = "__auto_protocol__";
      }

      // Cập nhật trạng thái học (thread-safe với mutex)
      if (_learnMutex)
        xSemaphoreTake(_learnMutex, portMAX_DELAY);
        
      // Lưu requestId để gửi kết quả về sau
      if (_learnRequestId) {
        strncpy(_learnRequestId, req, 39);
        _learnRequestId[39] = '\0';
      }
      // Lưu commandKey (tên nút đang học)
      if (_learnCommandKey) {
        strncpy(_learnCommandKey, key, 63);
        _learnCommandKey[63] = '\0';
      }
      
      if (_learnMutex)
        xSemaphoreGive(_learnMutex);

      // Chuyển FSM sang trạng thái WAITING để IrLearnTask bắt đầu thu
      *_learnState = LearnState::WAITING;
      Serial.println("[MQTT] Learn started -> FSM: WAITING");
    }
  }
  // ========== Xử lý lệnh dừng học IR ==========
  // Topic: smartir/<deviceId>/cmd/learn_stop
  else if (topicStr.endsWith("/cmd/learn_stop")) {
    if (_learnState) {
      // Chuyển FSM sang CANCELLED để IrLearnTask dừng
      *_learnState = LearnState::CANCELLED;
      Serial.println("[MQTT] Learn stopped -> FSM: CANCELLED");
    }
  }
  // ========== Xử lý lệnh OTA update ==========
  // Topic: smartir/<deviceId>/cmd/ota
  // Payload: {"requestId":"...", "url":"http://server:5000/api/ota/download/firmware.bin", "md5":"abc123..."}
  else if (topicStr.endsWith("/cmd/ota")) {
    if (_otaService) {
      const char *req = doc["requestId"] | "";
      const char *url = doc["url"] | "";
      const char *md5 = doc["md5"] | "";
      
      if (strlen(url) > 0) {
        _otaService->setOtaRequest(url, req, md5);
        Serial.printf("[MQTT] OTA request received: %s\n", url);
      } else {
        // URL trống thì gửi ACK lỗi
        queuePendingAck(req, false, "ota url empty", 0);
      }
    }
  }
}

// ================== Vòng lặp chính MQTT ==================
// Gọi trong NetTask để duy trì kết nối và xử lý tin nhắn
void MqttService::loop() {
  const bool mqttConnected = _client && _client->connected();

  // Giới hạn reconnect để tránh spam Serial khi broker đang down.
  if (!mqttConnected) {
    const unsigned long now = millis();
    if (_lastReconnectAttemptMs == 0 ||
        (now - _lastReconnectAttemptMs >= _reconnectIntervalMs)) {
      _lastReconnectAttemptMs = now;
      reconnect();
    }
  } else {
    _lastReconnectAttemptMs = 0;
  }

  if (!_client) {
    flushPendingAcks();
    return;
  }
  
  // Gọi loop() của PubSubClient để xử lý tin nhắn đến
  // Dùng mutex để đảm bảo thread-safe
  if (_clientMutex)
    xSemaphoreTake(_clientMutex, portMAX_DELAY);
  _client->loop();
  if (_clientMutex)
    xSemaphoreGive(_clientMutex);

  flushPendingAcks();
}

bool MqttService::queuePendingAck(const char *requestId, bool ok,
                                  const char *error, uint32_t ts) {
  if (!_pendingAckQueue) {
    return false;
  }

  PendingAckMsg pending = {};
  if (requestId) {
    strncpy(pending.requestId, requestId, sizeof(pending.requestId) - 1);
    pending.requestId[sizeof(pending.requestId) - 1] = '\0';
  }
  pending.ok = ok;
  if (error && strlen(error) > 0) {
    strncpy(pending.error, error, sizeof(pending.error) - 1);
    pending.error[sizeof(pending.error) - 1] = '\0';
  } else {
    pending.error[0] = '\0';
  }
  pending.ts = ts > 0 ? ts : (uint32_t)(millis() / 1000);

  if (xQueueSend(_pendingAckQueue, &pending, 0) != pdTRUE) {
    Serial.println("[MQTT] pending ack queue full, dropping ack");
    return false;
  }
  return true;
}

void MqttService::flushPendingAcks() {
  if (!_pendingAckQueue) {
    return;
  }
  if (!_client || !_client->connected()) {
    return;
  }

  PendingAckMsg pending = {};
  while (xQueueReceive(_pendingAckQueue, &pending, 0) == pdTRUE) {
    const char *errorPtr =
        pending.error[0] != '\0' ? pending.error : nullptr;
    publishAck(pending.requestId, pending.ok, errorPtr, pending.ts);
  }
}

// ================== Gửi ACK về server ==================
// Xác nhận đã xử lý lệnh (thành công/thất bại)
// Topic: smartir/<deviceId>/tele/ack
// Payload: {"requestId":"...", "ok":true/false, "error":"...", "ts":123456}
bool MqttService::publishAck(const char *requestId, bool ok, const char *error,
                             uint32_t ts) {
  if (!_client || !_client->connected())
    return false;

  // Tạo JSON response
  DynamicJsonDocument doc(256);
  doc["requestId"] = requestId;   // ID request để server map kết quả
  doc["ok"] = ok;                 // true = thành công, false = lỗi
  if (error && strlen(error) > 0)
    doc["error"] = error;         // Thông báo lỗi (nếu có)
  else
    doc["error"] = nullptr;
  doc["ts"] = ts;                 // Timestamp

  String output;
  serializeJson(doc, output);
  
  // Tạo topic publish
  String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
  String topic = "smartir/" + deviceId + "/tele/ack";
  
  // Publish với mutex để thread-safe
  bool publishedOk = false;
  if (_clientMutex)
    xSemaphoreTake(_clientMutex, portMAX_DELAY);
  publishedOk = _client->publish(topic.c_str(), output.c_str());
  if (_clientMutex)
    xSemaphoreGive(_clientMutex);
    
  // In debug
  Serial.print("MQTT TX ack (");
  Serial.print(publishedOk ? "ok" : "fail");
  Serial.print("): ");
  Serial.print(topic);
  Serial.print(" -> ");
  Serial.println(output);
  
  return publishedOk;
}

// ================== Gửi kết quả học IR về server ==================
// Được gọi sau khi IrLearnTask thu được tín hiệu IR
// Topic: smartir/<deviceId>/tele/learn_result
// Payload: {"requestId":"...", "commandKey":"power", "protocol":"NEC", "bits":32, "raw_data":[9000,4500,...]}
bool MqttService::publishLearnResult(const char *requestId,
                                     const char *commandKey,
                                     const char *protocol, uint16_t bits,
                                     const std::vector<uint16_t> *rawData) {
  if (!_client || !_client->connected())
    return false;

  // Tạo JSON với buffer lớn (raw_data có thể dài)
  DynamicJsonDocument doc(4096);
  doc["requestId"] = requestId;       // ID request ban đầu
  doc["commandKey"] = commandKey;     // Tên nút đã học
  
  // Protocol đã nhận diện (NEC, SONY, PANASONIC,...)
  if (protocol && strlen(protocol) > 0)
    doc["protocol"] = protocol;
  if (bits > 0)
    doc["bits"] = bits;               // Số bit của mã IR

  // Raw timing data (microseconds)
  // Dùng để replay chính xác tín hiệu IR
  if (rawData && rawData->size() > 0) {
    JsonArray rawArr = doc.createNestedArray("raw_data");
    for (uint16_t v : *rawData) {
      rawArr.add(v);
    }
  }

  String output;
  serializeJson(doc, output);
  
  String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
  String topic = "smartir/" + deviceId + "/tele/learn_result";
  
  bool ok = false;
  if (_clientMutex)
    xSemaphoreTake(_clientMutex, portMAX_DELAY);
  ok = _client->publish(topic.c_str(), output.c_str());
  if (_clientMutex)
    xSemaphoreGive(_clientMutex);
    
  // In debug
  Serial.print("MQTT TX learn_result (");
  Serial.print(ok ? "ok" : "fail");
  Serial.print("): ");
  Serial.print(topic);
  Serial.print(" raw_count=");
  Serial.println(rawData ? rawData->size() : 0);
  
  return ok;
}

// ================== Gửi trạng thái heartbeat ==================
// Gửi định kỳ để server biết thiết bị còn online
// Topic: smartir/<deviceId>/tele/status
// Payload: {"wifi":true, "mqtt":true, "ts":123456}
bool MqttService::publishStatus(bool wifiOk, bool mqttOk, uint32_t ts) {
  if (!_client || !_client->connected())
    return false;

  DynamicJsonDocument doc(256);
  doc["wifi"] = wifiOk;     // Trạng thái WiFi
  doc["mqtt"] = mqttOk;     // Trạng thái MQTT
  doc["ts"] = ts;           // Timestamp (uptime/seconds)

  String output;
  serializeJson(doc, output);
  
  String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
  String topic = "smartir/" + deviceId + "/tele/status";
  
  bool ok = false;
  if (_clientMutex)
    xSemaphoreTake(_clientMutex, portMAX_DELAY);
  ok = _client->publish(topic.c_str(), output.c_str());
  if (_clientMutex)
    xSemaphoreGive(_clientMutex);
    
  return ok;
}

// ================== Gửi ACK OTA về server ==================
// Báo cáo tiến trình và kết quả OTA update
// Topic: smartir/<deviceId>/tele/ota_ack
// Payload: {"requestId":"...", "ok":true/false, "error":"...", "progress":100}
bool MqttService::publishOtaAck(const char *requestId, bool ok, const char *error, int progress) {
  if (!_client || !_client->connected())
    return false;

  DynamicJsonDocument doc(256);
  doc["requestId"] = requestId;   // ID request OTA
  doc["ok"] = ok;                 // true = thành công, false = lỗi
  if (error && strlen(error) > 0)
    doc["error"] = error;         // Thông báo lỗi (nếu có)
  else
    doc["error"] = nullptr;
  doc["progress"] = progress;     // Tiến độ (0-100%)

  String output;
  serializeJson(doc, output);
  
  String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
  String topic = "smartir/" + deviceId + "/tele/ota_ack";
  
  bool publishedOk = false;
  if (_clientMutex)
    xSemaphoreTake(_clientMutex, portMAX_DELAY);
  publishedOk = _client->publish(topic.c_str(), output.c_str());
  if (_clientMutex)
    xSemaphoreGive(_clientMutex);
    
  Serial.print("[OTA] ACK (");
  Serial.print(publishedOk ? "sent" : "fail");
  Serial.print("): ok=");
  Serial.print(ok);
  Serial.print(", progress=");
  Serial.print(progress);
  if (error) {
    Serial.print(", error=");
    Serial.print(error);
  }
  Serial.println();
  
  return publishedOk;
}
