#include "ConfigManager.h"

void ConfigManager::begin() {
  uint64_t chipid = ESP.getEfuseMac();
  _deviceId =
      String((uint16_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX);

  _prefs.begin("smart-ir", true);
  _mqttIp = _prefs.getString("mqtt_ip", "");
  _mqttPort = _prefs.getInt("mqtt_port", 1883);
  _mqttUser = _prefs.getString("mqtt_user", "");
  _mqttPass = _prefs.getString("mqtt_pass", "");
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
