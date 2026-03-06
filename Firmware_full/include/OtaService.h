#ifndef OTA_SERVICE_H
#define OTA_SERVICE_H

#include <Arduino.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>

// Forward declaration
class MqttService;

class OtaService {
public:
    OtaService();
    
    // Khởi tạo OTA service
    void begin(MqttService* mqttService, uint8_t ledPin);
    
    // Kiểm tra và thực hiện OTA nếu có yêu cầu
    // Gọi trong OtaTask loop
    void loop();
    
    // Kiểm tra trạng thái OTA
    bool isInProgress() const { return _otaInProgress; }
    
    // Set OTA request (được gọi từ MqttService khi nhận lệnh)
    void setOtaRequest(const char* url, const char* requestId, const char* md5);
    
    // Lấy con trỏ state để MqttService có thể set trực tiếp
    volatile bool* getProgressFlag() { return &_otaInProgress; }
    char* getUrlBuffer() { return _otaUrl; }
    char* getRequestIdBuffer() { return _otaRequestId; }
    char* getMd5Buffer() { return _otaMd5; }
    SemaphoreHandle_t getMutex() { return _otaMutex; }

private:
    // Thực hiện HTTP OTA
    void performHttpOta(const char* url, const char* requestId, const char* expectedMd5);
    
    // State
    volatile bool _otaInProgress = false;
    char _otaUrl[256] = {0};
    char _otaRequestId[40] = {0};
    char _otaMd5[33] = {0};
    SemaphoreHandle_t _otaMutex = nullptr;
    
    // Dependencies
    MqttService* _mqttService = nullptr;
    uint8_t _ledPin = 0;
};

#endif
