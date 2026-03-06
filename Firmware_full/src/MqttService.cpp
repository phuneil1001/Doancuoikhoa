#include "MqttService.h"
#include "OtaService.h"
#include <Arduino.h>
#include <IRutils.h>
#include <climits>
#include <cstring>
#include <cstdlib>

// ================== Biáº¿n toÃ n cá»¥c ==================
// Con trá» toÃ n cá»¥c Ä‘á»ƒ callback MQTT cÃ³ thá»ƒ truy cáº­p instance MqttService
static MqttService *g_mqttService = nullptr;

// Callback toÃ n cá»¥c cho MQTT (khÃ´ng sá»­ dá»¥ng trá»±c tiáº¿p, dÃ¹ng lambda thay tháº¿)
void globalMqttCallback(char *topic, byte *payload, unsigned int length) {
  if (g_mqttService) {
    // CÃ³ thá»ƒ gá»i g_mqttService->mqttCallback() á»Ÿ Ä‘Ã¢y náº¿u cáº§n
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
// Khá»Ÿi táº¡o MqttService vá»›i ConfigManager Ä‘á»ƒ láº¥y cáº¥u hÃ¬nh MQTT
MqttService::MqttService(ConfigManager *config) {
  _config = config;           // LÆ°u con trá» ConfigManager
  _client = nullptr;          // Client MQTT chÆ°a khá»Ÿi táº¡o
  g_mqttService = this;       // GÃ¡n instance toÃ n cá»¥c
  _currentPort = 0;           // Port hiá»‡n táº¡i chÆ°a xÃ¡c Ä‘á»‹nh
  _clientMutex = xSemaphoreCreateMutex();  // Táº¡o mutex Ä‘á»ƒ báº£o vá»‡ truy cáº­p MQTT client (thread-safe)
  _pendingAckQueue = xQueueCreate(12, sizeof(PendingAckMsg));
}

// ================== Khá»Ÿi táº¡o káº¿t ná»‘i MQTT ==================
// Äá»c cáº¥u hÃ¬nh tá»« ConfigManager vÃ  táº¡o PubSubClient phÃ¹ há»£p
void MqttService::begin() {
  String ip = _config->getMqttServer();   // Láº¥y Ä‘á»‹a chá»‰ MQTT broker
  int port = _config->getMqttPort();      // Láº¥y port MQTT

  if (ip != "") {
    _currentIp = ip;
    _currentPort = port;
    
    // Náº¿u port 8883 (TLS/SSL) thÃ¬ dÃ¹ng WiFiClientSecure
    // HiveMQ Cloud yÃªu cáº§u TLS trÃªn port 8883
    if (port == 8883) {
      _espClientSecure.setInsecure();     // Bá» qua xÃ¡c thá»±c certificate (Ä‘Æ¡n giáº£n hÃ³a)
      if (_client) delete _client;        // Giáº£i phÃ³ng client cÅ© náº¿u cÃ³
      _client = new PubSubClient(_espClientSecure);  // Táº¡o client vá»›i káº¿t ná»‘i báº£o máº­t
    } else {
      // Port thÆ°á»ng (1883) dÃ¹ng WiFiClient khÃ´ng báº£o máº­t
      if (_client) delete _client;
      _client = new PubSubClient(_espClient);
    }
    
    _client->setServer(_currentIp.c_str(), port);  // Cáº¥u hÃ¬nh Ä‘á»‹a chá»‰ broker
    
    // Äáº·t callback xá»­ lÃ½ tin nháº¯n MQTT nháº­n Ä‘Æ°á»£c
    // DÃ¹ng lambda Ä‘á»ƒ gá»i method cá»§a class
    _client->setCallback(
        [this](char *topic, uint8_t *payload, unsigned int length) {
          this->mqttCallback(topic, payload, length);
        });
  }
}

// ================== Kiá»ƒm tra tráº¡ng thÃ¡i káº¿t ná»‘i ==================
// Tráº£ vá» true náº¿u Ä‘ang káº¿t ná»‘i vá»›i MQTT broker
bool MqttService::isConnected() { return _client && _client->connected(); }

// ================== Setter cho Command Queue ==================
// Äáº·t queue Ä‘á»ƒ nháº­n lá»‡nh IR tá»« MQTT vÃ  chuyá»ƒn cho IrTxTask xá»­ lÃ½
void MqttService::setCommandQueue(QueueHandle_t cmdQ) { _cmdQueue = cmdQ; }

// ================== Setter cho Learning State ==================
// Äáº·t cÃ¡c biáº¿n chia sáº» vá»›i IrLearnTask Ä‘á»ƒ Ä‘iá»u khiá»ƒn cháº¿ Ä‘á»™ há»c IR
void MqttService::setLearningState(volatile LearnState *learnState,
                                   char *learnRequestId,
                                   char *learnCommandKey,
                                   SemaphoreHandle_t learnMutex) {
  _learnState = learnState;             // FSM state cho cháº¿ Ä‘á»™ há»c
  _learnRequestId = learnRequestId;     // ID request Ä‘ang há»c
  _learnCommandKey = learnCommandKey;   // Key lá»‡nh Ä‘ang há»c (vd: "power", "vol_up")
  _learnMutex = learnMutex;             // Mutex báº£o vá»‡ cÃ¡c biáº¿n trÃªn
}

// ================== Setter cho Device ID ==================
// Äáº·t ID thiáº¿t bá»‹ dÃ¹ng trong topic MQTT (smartir/<deviceId>/...)
void MqttService::setDeviceId(const String &deviceId) { _deviceId = deviceId; }

// ================== Setter cho OTA Service ==================
void MqttService::setOtaService(OtaService* otaService) {
  _otaService = otaService;
}

// ================== Káº¿t ná»‘i láº¡i MQTT ==================
// Tá»± Ä‘á»™ng káº¿t ná»‘i láº¡i khi máº¥t káº¿t ná»‘i hoáº·c cáº¥u hÃ¬nh thay Ä‘á»•i
void MqttService::reconnect() {
  String ip = _config->getMqttServer();
  int port = _config->getMqttPort();
  
  if (ip == "")
    return;  // KhÃ´ng cÃ³ cáº¥u hÃ¬nh thÃ¬ thoÃ¡t

  // Kiá»ƒm tra náº¿u IP hoáº·c port thay Ä‘á»•i thÃ¬ táº¡o láº¡i client
  if (ip != _currentIp || port != _currentPort) {
    _currentIp = ip;
    _currentPort = port;
    
    // Táº¡o láº¡i client phÃ¹ há»£p vá»›i port (TLS hoáº·c khÃ´ng TLS)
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

  // Náº¿u chÆ°a káº¿t ná»‘i thÃ¬ thá»±c hiá»‡n káº¿t ná»‘i
  if (_client && !_client->connected()) {
    // Táº¡o Client ID duy nháº¥t tá»« MAC address cá»§a ESP32
    uint64_t chipid = ESP.getEfuseMac();
    String chipIdStr =
        String((uint16_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX);
    String clientId = "ESP32-" + chipIdStr;
    
    // Láº¥y thÃ´ng tin xÃ¡c thá»±c tá»« config
    String mqttUser = _config->getMqttUser();
    String mqttPass = _config->getMqttPass();
    
    // In thÃ´ng tin debug
    Serial.print("MQTT connecting to ");
    Serial.print(_currentIp);
    Serial.print(":");
    Serial.print(_currentPort);
    Serial.print(" as ");
    Serial.println(clientId);

    bool connected = false;
    
    // Káº¿t ná»‘i vá»›i hoáº·c khÃ´ng cÃ³ xÃ¡c thá»±c
    if (mqttUser.length() > 0 && mqttPass.length() > 0) {
      // Káº¿t ná»‘i cÃ³ username/password (HiveMQ Cloud yÃªu cáº§u)
      connected = _client->connect(clientId.c_str(), mqttUser.c_str(), mqttPass.c_str());
    } else {
      // Káº¿t ná»‘i khÃ´ng xÃ¡c thá»±c (broker local)
      connected = _client->connect(clientId.c_str());
    }
    
    if (connected) {
      Serial.println("MQTT connected.");
      
      // Láº¥y Device ID Ä‘á»ƒ subscribe cÃ¡c topic lá»‡nh
      String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
      
      // Subscribe cÃ¡c topic lá»‡nh tá»« server
      String subSend = "smartir/" + deviceId + "/cmd/send";           // Gá»­i IR theo protocol
      String subLearnStart = "smartir/" + deviceId + "/cmd/learn_start";  // Báº¯t Ä‘áº§u há»c IR
      String subLearnStop = "smartir/" + deviceId + "/cmd/learn_stop";    // Dá»«ng há»c IR
      String subSendRaw = "smartir/" + deviceId + "/cmd/send_raw";        // Gá»­i IR raw data
      String subOta = "smartir/" + deviceId + "/cmd/ota";                 // OTA update
      String subVoiceMap = "smartir/" + deviceId + "/cmd/voice_map";      // Cáº­p nháº­t voice map

      _client->subscribe(subSend.c_str());
      _client->subscribe(subLearnStart.c_str());
      _client->subscribe(subLearnStop.c_str());
      _client->subscribe(subSendRaw.c_str());
      _client->subscribe(subOta.c_str());
      _client->subscribe(subVoiceMap.c_str());
      
      Serial.println("MQTT subscribed to command topics (including OTA).");
    } else {
      // In mÃ£ lá»—i náº¿u káº¿t ná»‘i tháº¥t báº¡i
      Serial.print("MQTT connect failed, state=");
      Serial.println(_client->state());
    }
  }
}

// ================== Callback xá»­ lÃ½ tin nháº¯n MQTT ==================
// ÄÆ°á»£c gá»i má»—i khi nháº­n tin nháº¯n tá»« cÃ¡c topic Ä‘Ã£ subscribe
void MqttService::mqttCallback(char *topic, byte *payload,
                               unsigned int length) {
  // Chuyá»ƒn payload bytes thÃ nh String
  String message;
  for (unsigned int i = 0; i < length; i++)
    message += (char)payload[i];

  // In debug thÃ´ng tin nháº­n Ä‘Æ°á»£c
  Serial.print("MQTT RX topic: ");
  Serial.println(topic);
  Serial.print("MQTT RX payload: ");
  Serial.println(message);

  // Parse JSON payload
  DynamicJsonDocument doc(8192);  // Buffer 8KB cho JSON lá»›n (raw data cÃ³ thá»ƒ dÃ i)
  DeserializationError error = deserializeJson(doc, message);
  if (error)
    return;  // Bá» qua náº¿u parse lá»—i

  String topicStr(topic);

  // ========== Xá»­ lÃ½ lá»‡nh gá»­i IR theo protocol ==========
  // Topic: smartir/<deviceId>/cmd/send
  // Payload: {"requestId":"...", "commandKey":"power", "protocol":"NEC", "value":"0x20DF10EF", "nbits":32}
  if (topicStr.endsWith("/cmd/send")) {
    if (!_cmdQueue)
      return;  // Queue chÆ°a Ä‘Æ°á»£c set thÃ¬ bá» qua

    // Khá»Ÿi táº¡o struct CommandMsg
    CommandMsg cmd = {};
    cmd.isRaw = false;          // KhÃ´ng pháº£i raw data
    cmd.rawData = nullptr;
    cmd.hasProtocol = false;    // Máº·c Ä‘á»‹nh chÆ°a cÃ³ protocol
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
    
    // Láº¥y cÃ¡c trÆ°á»ng cÆ¡ báº£n tá»« JSON
    const char *req = doc["requestId"] | "";
    const char *key = doc["commandKey"] | "";
    uint32_t ts = doc["ts"] | 0;

    // Copy an toÃ n vÃ o buffer (trÃ¡nh buffer overflow)
    strncpy(cmd.requestId, req, sizeof(cmd.requestId) - 1);
    cmd.requestId[sizeof(cmd.requestId) - 1] = '\0';
    strncpy(cmd.commandKey, key, sizeof(cmd.commandKey) - 1);
    cmd.commandKey[sizeof(cmd.commandKey) - 1] = '\0';
    cmd.ts = ts;
    cmd.repeat = clampRepeat(readRepeat(doc));
    cmd.freqKhz = clampFreqKhz(doc["freq_khz"] | 38);

    // Xá»­ lÃ½ trÆ°á»ng protocol (tÃ¹y chá»n, dÃ¹ng cho preset commands)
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
    // Gá»­i lá»‡nh vÃ o queue Ä‘á»ƒ IrTxTask xá»­ lÃ½
    if (xQueueSend(_cmdQueue, &cmd, 0) != pdTRUE) {
      // Queue Ä‘áº§y thÃ¬ gá»­i ACK lá»—i (qua queue ná»™i bá»™ Ä‘á»ƒ trÃ¡nh publish trong callback MQTT)
      queuePendingAck(cmd.requestId, false, "Queue day", cmd.ts);
    }
  }
  // ========== Xá»­ lÃ½ lá»‡nh gá»­i IR raw data ==========
  // Topic: smartir/<deviceId>/cmd/send_raw
  // Payload: {"requestId":"...", "commandKey":"power", "raw_data":[9000,4500,560,...]}
  else if (topicStr.endsWith("/cmd/send_raw")) {
    if (!_cmdQueue)
      return;

    CommandMsg cmd = {};
    cmd.isRaw = true;           // ÄÃ¡nh dáº¥u lÃ  raw data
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

    // Parse máº£ng raw_data tá»« JSON
    JsonArray rawArr = doc["raw_data"].as<JsonArray>();
    if (rawArr.isNull() || rawArr.size() == 0) {
      // KhÃ´ng cÃ³ raw_data thÃ¬ gá»­i ACK lá»—i
      queuePendingAck(cmd.requestId, false, "raw_data empty", cmd.ts);
      return;
    }

    // Táº¡o vector chá»©a raw timing data
    // Má»—i pháº§n tá»­ lÃ  thá»i gian (microseconds) cá»§a xung HIGH/LOW
    cmd.rawData = new std::vector<uint16_t>();
    cmd.rawData->reserve(rawArr.size());
    for (JsonVariant v : rawArr) {
      cmd.rawData->push_back(v.as<uint16_t>());
    }

    // Gá»­i vÃ o queue, náº¿u tháº¥t báº¡i thÃ¬ giáº£i phÃ³ng memory
    if (xQueueSend(_cmdQueue, &cmd, 0) != pdTRUE) {
      delete cmd.rawData;
      queuePendingAck(cmd.requestId, false, "Queue day", cmd.ts);
    }
  }
  // ========== Xá»­ lÃ½ lá»‡nh báº¯t Ä‘áº§u há»c IR ==========
  // Topic: smartir/<deviceId>/cmd/learn_start
  // Payload: {"requestId":"...", "commandKey":"power"}
  else if (topicStr.endsWith("/cmd/learn_start")) {
    if (_learnState) {
      const char *req = doc["requestId"] | "";
      const char *key = doc["commandKey"] | "";
      if (!key || strlen(key) == 0) {
        key = "__auto_protocol__";
      }

      // Cáº­p nháº­t tráº¡ng thÃ¡i há»c (thread-safe vá»›i mutex)
      if (_learnMutex)
        xSemaphoreTake(_learnMutex, portMAX_DELAY);
        
      // LÆ°u requestId Ä‘á»ƒ gá»­i káº¿t quáº£ vá» sau
      if (_learnRequestId) {
        strncpy(_learnRequestId, req, 39);
        _learnRequestId[39] = '\0';
      }
      // LÆ°u commandKey (tÃªn nÃºt Ä‘ang há»c)
      if (_learnCommandKey) {
        strncpy(_learnCommandKey, key, 63);
        _learnCommandKey[63] = '\0';
      }
      
      if (_learnMutex)
        xSemaphoreGive(_learnMutex);

      // Chuyá»ƒn FSM sang tráº¡ng thÃ¡i WAITING Ä‘á»ƒ IrLearnTask báº¯t Ä‘áº§u thu
      *_learnState = LearnState::WAITING;
      Serial.println("[MQTT] Learn started -> FSM: WAITING");
    }
  }
  // ========== Xá»­ lÃ½ lá»‡nh dá»«ng há»c IR ==========
  // Topic: smartir/<deviceId>/cmd/learn_stop
  else if (topicStr.endsWith("/cmd/learn_stop")) {
    if (_learnState) {
      // Chuyá»ƒn FSM sang CANCELLED Ä‘á»ƒ IrLearnTask dá»«ng
      *_learnState = LearnState::CANCELLED;
      Serial.println("[MQTT] Learn stopped -> FSM: CANCELLED");
    }
  }
  // ========== Xá»­ lÃ½ cáº­p nháº­t voice mapping ==========
  // Topic: smartir/<deviceId>/cmd/voice_map
  // Payload:
  // {
  //   "requestId":"...",
  //   "ts":12345,
  //   "voiceOn":{"commandKey":"power_on","raw_data":[...]},
  //   "voiceOff":{"commandKey":"power_off","protocol":"COOLIX","value":"0xB2BF00","nbits":24}
  // }
  else if (topicStr.endsWith("/cmd/voice_map")) {
    const char *req = doc["requestId"] | "";
    uint32_t ts = doc["ts"] | (uint32_t)(millis() / 1000);

    const JsonObject voiceOnObj = doc["voiceOn"].as<JsonObject>();
    const JsonObject voiceOffObj = doc["voiceOff"].as<JsonObject>();
    if (voiceOnObj.isNull() || voiceOffObj.isNull()) {
      queuePendingAck(req, false, "voiceOn/voiceOff required", ts);
      return;
    }

    const char *voiceOnKey = voiceOnObj["commandKey"] | "";
    const char *voiceOffKey = voiceOffObj["commandKey"] | "";
    const bool voiceOnHasRaw =
        voiceOnObj.containsKey("raw_data") &&
        voiceOnObj["raw_data"].is<JsonArray>() &&
        voiceOnObj["raw_data"].as<JsonArray>().size() > 0;
    const bool voiceOffHasRaw =
        voiceOffObj.containsKey("raw_data") &&
        voiceOffObj["raw_data"].is<JsonArray>() &&
        voiceOffObj["raw_data"].as<JsonArray>().size() > 0;
    const bool voiceOnHasProtocol =
        voiceOnObj.containsKey("protocol") &&
        strlen(voiceOnObj["protocol"] | "") > 0;
    const bool voiceOffHasProtocol =
        voiceOffObj.containsKey("protocol") &&
        strlen(voiceOffObj["protocol"] | "") > 0;
    if (strlen(voiceOnKey) == 0 || strlen(voiceOffKey) == 0 ||
        (!voiceOnHasRaw && !voiceOnHasProtocol) ||
        (!voiceOffHasRaw && !voiceOffHasProtocol)) {
      queuePendingAck(req, false, "invalid voice map payload", ts);
      return;
    }

    String voiceOnPayloadJson;
    String voiceOffPayloadJson;
    serializeJson(voiceOnObj, voiceOnPayloadJson);
    serializeJson(voiceOffObj, voiceOffPayloadJson);
    if (voiceOnPayloadJson.length() == 0 || voiceOffPayloadJson.length() == 0) {
      queuePendingAck(req, false, "serialize voice map failed", ts);
      return;
    }

    if (!_config->saveVoiceMappingPayload(voiceOnKey, voiceOnPayloadJson,
                                          voiceOffKey, voiceOffPayloadJson,
                                          ts)) {
      queuePendingAck(req, false, "save voice map failed", ts);
      return;
    }

    Serial.printf("[MQTT] voice_map saved on=%s off=%s\n", voiceOnKey,
                  voiceOffKey);
    queuePendingAck(req, true, "", ts);
  }
  // ========== Xá»­ lÃ½ lá»‡nh OTA update ==========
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
        // URL trá»‘ng thÃ¬ gá»­i ACK lá»—i
        queuePendingAck(req, false, "ota url empty", 0);
      }
    }
  }
}

// ================== VÃ²ng láº·p chÃ­nh MQTT ==================
// Gá»i trong NetTask Ä‘á»ƒ duy trÃ¬ káº¿t ná»‘i vÃ  xá»­ lÃ½ tin nháº¯n
void MqttService::loop() {
  if (!_client) {
    reconnect();  // Client chÆ°a táº¡o thÃ¬ táº¡o vÃ  káº¿t ná»‘i
    flushPendingAcks();
    return;
  }
  
  if (!_client->connected()) {
    reconnect();  // Máº¥t káº¿t ná»‘i thÃ¬ káº¿t ná»‘i láº¡i
  }
  
  // Gá»i loop() cá»§a PubSubClient Ä‘á»ƒ xá»­ lÃ½ tin nháº¯n Ä‘áº¿n
  // DÃ¹ng mutex Ä‘á»ƒ Ä‘áº£m báº£o thread-safe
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

// ================== Gá»­i ACK vá» server ==================
// XÃ¡c nháº­n Ä‘Ã£ xá»­ lÃ½ lá»‡nh (thÃ nh cÃ´ng/tháº¥t báº¡i)
// Topic: smartir/<deviceId>/tele/ack
// Payload: {"requestId":"...", "ok":true/false, "error":"...", "ts":123456}
bool MqttService::publishAck(const char *requestId, bool ok, const char *error,
                             uint32_t ts) {
  if (!_client || !_client->connected())
    return false;

  // Táº¡o JSON response
  DynamicJsonDocument doc(256);
  doc["requestId"] = requestId;   // ID request Ä‘á»ƒ server map káº¿t quáº£
  doc["ok"] = ok;                 // true = thÃ nh cÃ´ng, false = lá»—i
  if (error && strlen(error) > 0)
    doc["error"] = error;         // ThÃ´ng bÃ¡o lá»—i (náº¿u cÃ³)
  else
    doc["error"] = nullptr;
  doc["ts"] = ts;                 // Timestamp

  String output;
  serializeJson(doc, output);
  
  // Táº¡o topic publish
  String deviceId = _deviceId.length() > 0 ? _deviceId : _config->getDeviceId();
  String topic = "smartir/" + deviceId + "/tele/ack";
  
  // Publish vá»›i mutex Ä‘á»ƒ thread-safe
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

// ================== Gá»­i káº¿t quáº£ há»c IR vá» server ==================
// ÄÆ°á»£c gá»i sau khi IrLearnTask thu Ä‘Æ°á»£c tÃ­n hiá»‡u IR
// Topic: smartir/<deviceId>/tele/learn_result
// Payload: {"requestId":"...", "commandKey":"power", "protocol":"NEC", "bits":32, "raw_data":[9000,4500,...]}
bool MqttService::publishLearnResult(const char *requestId,
                                     const char *commandKey,
                                     const char *protocol, uint16_t bits,
                                     const std::vector<uint16_t> *rawData) {
  if (!_client || !_client->connected())
    return false;

  // Táº¡o JSON vá»›i buffer lá»›n (raw_data cÃ³ thá»ƒ dÃ i)
  DynamicJsonDocument doc(4096);
  doc["requestId"] = requestId;       // ID request ban Ä‘áº§u
  doc["commandKey"] = commandKey;     // TÃªn nÃºt Ä‘Ã£ há»c
  
  // Protocol Ä‘Ã£ nháº­n diá»‡n (NEC, SONY, PANASONIC,...)
  if (protocol && strlen(protocol) > 0)
    doc["protocol"] = protocol;
  if (bits > 0)
    doc["bits"] = bits;               // Sá»‘ bit cá»§a mÃ£ IR

  // Raw timing data (microseconds)
  // DÃ¹ng Ä‘á»ƒ replay chÃ­nh xÃ¡c tÃ­n hiá»‡u IR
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

// ================== Gá»­i tráº¡ng thÃ¡i heartbeat ==================
// Gá»­i Ä‘á»‹nh ká»³ Ä‘á»ƒ server biáº¿t thiáº¿t bá»‹ cÃ²n online
// Topic: smartir/<deviceId>/tele/status
// Payload: {"wifi":true, "mqtt":true, "ts":123456}
bool MqttService::publishStatus(bool wifiOk, bool mqttOk, uint32_t ts) {
  if (!_client || !_client->connected())
    return false;

  DynamicJsonDocument doc(256);
  doc["wifi"] = wifiOk;     // Tráº¡ng thÃ¡i WiFi
  doc["mqtt"] = mqttOk;     // Tráº¡ng thÃ¡i MQTT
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

// ================== Gá»­i ACK OTA vá» server ==================
// BÃ¡o cÃ¡o tiáº¿n trÃ¬nh vÃ  káº¿t quáº£ OTA update
// Topic: smartir/<deviceId>/tele/ota_ack
// Payload: {"requestId":"...", "ok":true/false, "error":"...", "progress":100}
bool MqttService::publishOtaAck(const char *requestId, bool ok, const char *error, int progress) {
  if (!_client || !_client->connected())
    return false;

  DynamicJsonDocument doc(256);
  doc["requestId"] = requestId;   // ID request OTA
  doc["ok"] = ok;                 // true = thÃ nh cÃ´ng, false = lá»—i
  if (error && strlen(error) > 0)
    doc["error"] = error;         // ThÃ´ng bÃ¡o lá»—i (náº¿u cÃ³)
  else
    doc["error"] = nullptr;
  doc["progress"] = progress;     // Tiáº¿n Ä‘á»™ (0-100%)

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
