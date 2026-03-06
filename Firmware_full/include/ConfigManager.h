#ifndef CONFIG_MANAGER_H
#define CONFIG_MANAGER_H

#include <Preferences.h>
#include <Arduino.h>
#include <vector>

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
    bool saveVoiceMapping(const String& voiceOnKey,
                          const std::vector<uint16_t>& voiceOnRaw,
                          const String& voiceOffKey,
                          const std::vector<uint16_t>& voiceOffRaw,
                          uint32_t ts);
    bool saveVoiceMappingPayload(const String& voiceOnKey,
                                 const String& voiceOnPayloadJson,
                                 const String& voiceOffKey,
                                 const String& voiceOffPayloadJson,
                                 uint32_t ts);
    bool loadVoiceRawCommand(bool isVoiceOn, String& commandKey, std::vector<uint16_t>& rawData);
    bool loadVoiceCommandPayload(bool isVoiceOn, String& commandKey, String& payloadJson);

private:
    static String serializeRawCsv(const std::vector<uint16_t>& rawData);
    static bool parseRawCsv(const String& csv, std::vector<uint16_t>& outRawData);
    static String rawCsvToPayloadJson(const String& csv);
    static String rawDataToPayloadJson(const std::vector<uint16_t>& rawData);

    Preferences _prefs;
    String _deviceId;
    String _mqttIp;
    int _mqttPort;
    String _mqttUser;
    String _mqttPass;
    String _voiceOnKey;
    String _voiceOffKey;
    String _voiceOnRawCsv;
    String _voiceOffRawCsv;
    String _voiceOnPayloadJson;
    String _voiceOffPayloadJson;
};

#endif
