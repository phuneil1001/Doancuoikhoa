#ifndef MQTT_SERVICE_H
#define MQTT_SERVICE_H

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "ConfigManager.h"
#include "AppTypes.h"
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>

// Forward declaration
class OtaService;

class MqttService {
public:
    MqttService(ConfigManager* config);
    void begin();
    void loop();
    bool isConnected();
    void setCommandQueue(QueueHandle_t cmdQ);
    void setLearningState(volatile LearnState* learnState,
                          char* learnRequestId,
                          char* learnCommandKey,
                          SemaphoreHandle_t learnMutex);
    void setDeviceId(const String& deviceId);

    // OTA service setter
    void setOtaService(OtaService* otaService);

    bool publishAck(const char* requestId, bool ok, const char* error, uint32_t ts);
    bool publishLearnResult(const char* requestId,
                            const char* commandKey,
                            const char* protocol,
                            uint16_t bits,
                            const std::vector<uint16_t>* rawData);
    bool publishStatus(bool wifiOk, bool mqttOk, uint32_t ts);
    bool publishOtaAck(const char* requestId, bool ok, const char* error, int progress);

private:
    struct PendingAckMsg {
      char requestId[40];
      bool ok;
      char error[96];
      uint32_t ts;
    };

    void reconnect();
    void mqttCallback(char* topic, byte* payload, unsigned int length);
    bool queuePendingAck(const char* requestId, bool ok, const char* error, uint32_t ts);
    void flushPendingAcks();

    WiFiClient _espClient;
    WiFiClientSecure _espClientSecure;
    PubSubClient* _client;
    ConfigManager* _config;
    String _currentIp;
    int _currentPort;
    QueueHandle_t _cmdQueue = nullptr;
    volatile LearnState* _learnState = nullptr;
    char* _learnRequestId = nullptr;
    char* _learnCommandKey = nullptr;
    SemaphoreHandle_t _learnMutex = nullptr;
    String _deviceId;
    SemaphoreHandle_t _clientMutex = nullptr;
    QueueHandle_t _pendingAckQueue = nullptr;
    unsigned long _lastReconnectAttemptMs = 0;
    const unsigned long _reconnectIntervalMs = 300;  // reconnect quickly when disconnected
    unsigned long _lastReconnectLogMs = 0;
    const unsigned long _reconnectLogIntervalMs = 2000;  // print reconnect log every 2s

    // OTA service
    OtaService* _otaService = nullptr;
};

#endif
