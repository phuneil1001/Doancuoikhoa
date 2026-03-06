#ifndef CONFIG_MANAGER_H
#define CONFIG_MANAGER_H

#include <Preferences.h>
#include <Arduino.h>

class ConfigManager {
public:
    void begin();
    
    String getMqttServer();
    int getMqttPort();
    String getMqttUser();
    String getMqttPass();
    void setMqttConfig(const String& ip, int port, const String& user = "", const String& pass = "");
    String getDeviceId();
    void setDeviceId(const String& deviceId);

private:
    Preferences _prefs;
    String _deviceId;
    String _mqttIp;
    int _mqttPort;
    String _mqttUser;
    String _mqttPass;
};

#endif
