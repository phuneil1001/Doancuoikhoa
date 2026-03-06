#include "ConfigManager.h"

#include <cctype>
#include <cstdlib>

void ConfigManager::begin() {
  uint64_t chipid = ESP.getEfuseMac();
  _deviceId =
      String((uint16_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX);

  _prefs.begin("smart-ir", true);
  _mqttIp = _prefs.getString("mqtt_ip", "");
  _mqttPort = _prefs.getInt("mqtt_port", 1883);
  _mqttUser = _prefs.getString("mqtt_user", "");
  _mqttPass = _prefs.getString("mqtt_pass", "");
  _voiceOnKey = _prefs.getString("voice_on_key", "");
  _voiceOffKey = _prefs.getString("voice_off_key", "");
  _voiceOnRawCsv = _prefs.getString("voice_on_raw", "");
  _voiceOffRawCsv = _prefs.getString("voice_off_raw", "");
  _voiceOnPayloadJson = _prefs.getString("voice_on_payload", "");
  _voiceOffPayloadJson = _prefs.getString("voice_off_payload", "");
  _prefs.end();
}

String ConfigManager::getMqttServer() { return _mqttIp; }

int ConfigManager::getMqttPort() { return _mqttPort; }

String ConfigManager::getMqttUser() { return _mqttUser; }

String ConfigManager::getMqttPass() { return _mqttPass; }

void ConfigManager::setMqttConfig(const String &ip, int port, const String &user, const String &pass) {
  _prefs.begin("smart-ir", false);
  _prefs.putString("mqtt_ip", ip);
  _prefs.putInt("mqtt_port", port);
  _prefs.putString("mqtt_user", user);
  _prefs.putString("mqtt_pass", pass);
  _prefs.end();

  _mqttIp = ip;
  _mqttPort = port;
  _mqttUser = user;
  _mqttPass = pass;
}

String ConfigManager::getDeviceId() { return _deviceId; }

void ConfigManager::setDeviceId(const String &deviceId) {
  if (deviceId.length() > 0) {
    _deviceId = deviceId;
  }
}

bool ConfigManager::saveVoiceMapping(const String &voiceOnKey,
                                     const std::vector<uint16_t> &voiceOnRaw,
                                     const String &voiceOffKey,
                                     const std::vector<uint16_t> &voiceOffRaw,
                                     uint32_t ts) {
  if (voiceOnKey.isEmpty() || voiceOffKey.isEmpty()) {
    return false;
  }
  if (voiceOnRaw.empty() || voiceOffRaw.empty()) {
    return false;
  }

  const String onCsv = serializeRawCsv(voiceOnRaw);
  const String offCsv = serializeRawCsv(voiceOffRaw);
  const String onPayload = rawDataToPayloadJson(voiceOnRaw);
  const String offPayload = rawDataToPayloadJson(voiceOffRaw);
  if (onCsv.isEmpty() || offCsv.isEmpty()) {
    return false;
  }

  _prefs.begin("smart-ir", false);
  _prefs.putString("voice_on_key", voiceOnKey);
  _prefs.putString("voice_off_key", voiceOffKey);
  _prefs.putString("voice_on_raw", onCsv);
  _prefs.putString("voice_off_raw", offCsv);
  _prefs.putString("voice_on_payload", onPayload);
  _prefs.putString("voice_off_payload", offPayload);
  _prefs.putUInt("voice_map_ts", ts);
  _prefs.end();

  _voiceOnKey = voiceOnKey;
  _voiceOffKey = voiceOffKey;
  _voiceOnRawCsv = onCsv;
  _voiceOffRawCsv = offCsv;
  _voiceOnPayloadJson = onPayload;
  _voiceOffPayloadJson = offPayload;
  return true;
}

bool ConfigManager::saveVoiceMappingPayload(const String &voiceOnKey,
                                            const String &voiceOnPayloadJson,
                                            const String &voiceOffKey,
                                            const String &voiceOffPayloadJson,
                                            uint32_t ts) {
  if (voiceOnKey.isEmpty() || voiceOffKey.isEmpty()) {
    return false;
  }
  if (voiceOnPayloadJson.isEmpty() || voiceOffPayloadJson.isEmpty()) {
    return false;
  }

  _prefs.begin("smart-ir", false);
  _prefs.putString("voice_on_key", voiceOnKey);
  _prefs.putString("voice_off_key", voiceOffKey);
  _prefs.putString("voice_on_payload", voiceOnPayloadJson);
  _prefs.putString("voice_off_payload", voiceOffPayloadJson);
  _prefs.putUInt("voice_map_ts", ts);
  _prefs.end();

  _voiceOnKey = voiceOnKey;
  _voiceOffKey = voiceOffKey;
  _voiceOnPayloadJson = voiceOnPayloadJson;
  _voiceOffPayloadJson = voiceOffPayloadJson;
  return true;
}

bool ConfigManager::loadVoiceRawCommand(bool isVoiceOn, String &commandKey,
                                        std::vector<uint16_t> &rawData) {
  commandKey = isVoiceOn ? _voiceOnKey : _voiceOffKey;
  String csv = isVoiceOn ? _voiceOnRawCsv : _voiceOffRawCsv;

  if (commandKey.isEmpty() || csv.isEmpty()) {
    _prefs.begin("smart-ir", true);
    commandKey = isVoiceOn ? _prefs.getString("voice_on_key", "")
                           : _prefs.getString("voice_off_key", "");
    csv = isVoiceOn ? _prefs.getString("voice_on_raw", "")
                    : _prefs.getString("voice_off_raw", "");
    _prefs.end();
  }

  if (commandKey.isEmpty() || csv.isEmpty()) {
    return false;
  }

  rawData.clear();
  if (!parseRawCsv(csv, rawData)) {
    return false;
  }

  if (isVoiceOn) {
    _voiceOnKey = commandKey;
    _voiceOnRawCsv = csv;
  } else {
    _voiceOffKey = commandKey;
    _voiceOffRawCsv = csv;
  }
  return !rawData.empty();
}

bool ConfigManager::loadVoiceCommandPayload(bool isVoiceOn, String &commandKey,
                                            String &payloadJson) {
  commandKey = isVoiceOn ? _voiceOnKey : _voiceOffKey;
  payloadJson = isVoiceOn ? _voiceOnPayloadJson : _voiceOffPayloadJson;
  String legacyRawCsv = isVoiceOn ? _voiceOnRawCsv : _voiceOffRawCsv;

  if (commandKey.isEmpty() || payloadJson.isEmpty()) {
    _prefs.begin("smart-ir", true);
    commandKey = isVoiceOn ? _prefs.getString("voice_on_key", "")
                           : _prefs.getString("voice_off_key", "");
    payloadJson = isVoiceOn ? _prefs.getString("voice_on_payload", "")
                            : _prefs.getString("voice_off_payload", "");
    legacyRawCsv = isVoiceOn ? _prefs.getString("voice_on_raw", "")
                             : _prefs.getString("voice_off_raw", "");
    _prefs.end();
  }

  if (payloadJson.isEmpty() && !legacyRawCsv.isEmpty()) {
    payloadJson = rawCsvToPayloadJson(legacyRawCsv);
  }
  if (commandKey.isEmpty() || payloadJson.isEmpty()) {
    return false;
  }

  if (isVoiceOn) {
    _voiceOnKey = commandKey;
    _voiceOnPayloadJson = payloadJson;
    if (!legacyRawCsv.isEmpty()) _voiceOnRawCsv = legacyRawCsv;
  } else {
    _voiceOffKey = commandKey;
    _voiceOffPayloadJson = payloadJson;
    if (!legacyRawCsv.isEmpty()) _voiceOffRawCsv = legacyRawCsv;
  }
  return true;
}

String ConfigManager::serializeRawCsv(const std::vector<uint16_t> &rawData) {
  if (rawData.empty()) {
    return "";
  }

  String csv;
  csv.reserve(rawData.size() * 6);
  for (size_t i = 0; i < rawData.size(); ++i) {
    if (i > 0) {
      csv += ',';
    }
    csv += String(rawData[i]);
  }
  return csv;
}

bool ConfigManager::parseRawCsv(const String &csv,
                                std::vector<uint16_t> &outRawData) {
  if (csv.isEmpty()) {
    return false;
  }

  outRawData.clear();
  const char *start = csv.c_str();
  const char *cursor = start;

  while (*cursor != '\0') {
    while (*cursor != '\0' &&
           (std::isspace(static_cast<unsigned char>(*cursor)) ||
            *cursor == ',')) {
      cursor++;
    }
    if (*cursor == '\0') {
      break;
    }

    char *endPtr = nullptr;
    unsigned long value = strtoul(cursor, &endPtr, 10);
    if (endPtr == cursor || value > 65535UL) {
      outRawData.clear();
      return false;
    }

    outRawData.push_back(static_cast<uint16_t>(value));
    cursor = endPtr;
    while (*cursor != '\0' &&
           (std::isspace(static_cast<unsigned char>(*cursor)) ||
            *cursor == ',')) {
      cursor++;
    }
  }

  return !outRawData.empty();
}

String ConfigManager::rawCsvToPayloadJson(const String &csv) {
  std::vector<uint16_t> rawData;
  if (!parseRawCsv(csv, rawData)) {
    return "";
  }
  return rawDataToPayloadJson(rawData);
}

String ConfigManager::rawDataToPayloadJson(
    const std::vector<uint16_t> &rawData) {
  if (rawData.empty()) {
    return "";
  }
  String payload = "{\"raw_data\":[";
  for (size_t i = 0; i < rawData.size(); ++i) {
    if (i > 0) payload += ',';
    payload += String(rawData[i]);
  }
  payload += "],\"freq_khz\":38,\"repeat\":0}";
  return payload;
}
