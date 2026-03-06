#include "OtaService.h"
#include "MqttService.h"
#include <HTTPClient.h>
#include <Update.h>
#include <WiFi.h>

// Global instance để OtaTask có thể truy cập
static OtaService* g_otaService = nullptr;

// ================== Constructor ==================
OtaService::OtaService() {
    g_otaService = this;
}

// ================== Khởi tạo ==================
void OtaService::begin(MqttService* mqttService, uint8_t ledPin) {
    _mqttService = mqttService;
    _ledPin = ledPin;
    _otaMutex = xSemaphoreCreateMutex();
    
    Serial.println("[OTA] Service initialized");
}

// ================== Set OTA Request ==================
void OtaService::setOtaRequest(const char* url, const char* requestId, const char* md5) {
    if (_otaMutex) xSemaphoreTake(_otaMutex, portMAX_DELAY);
    
    strncpy(_otaRequestId, requestId, sizeof(_otaRequestId) - 1);
    _otaRequestId[sizeof(_otaRequestId) - 1] = '\0';
    
    strncpy(_otaUrl, url, sizeof(_otaUrl) - 1);
    _otaUrl[sizeof(_otaUrl) - 1] = '\0';
    
    if (md5 && strlen(md5) > 0) {
        strncpy(_otaMd5, md5, sizeof(_otaMd5) - 1);
        _otaMd5[sizeof(_otaMd5) - 1] = '\0';
    } else {
        _otaMd5[0] = '\0';
    }
    
    _otaInProgress = true;
    
    if (_otaMutex) xSemaphoreGive(_otaMutex);
    
    Serial.printf("[OTA] Request queued: %s\n", url);
}

// ================== Loop - Kiểm tra và thực hiện OTA ==================
void OtaService::loop() {
    if (!_otaInProgress || _otaUrl[0] == '\0') {
        return;
    }
    
    char url[256] = {0};
    char reqId[40] = {0};
    char md5[33] = {0};
    
    // Copy dữ liệu an toàn với mutex
    if (_otaMutex) xSemaphoreTake(_otaMutex, portMAX_DELAY);
    strncpy(url, _otaUrl, sizeof(url) - 1);
    strncpy(reqId, _otaRequestId, sizeof(reqId) - 1);
    strncpy(md5, _otaMd5, sizeof(md5) - 1);
    _otaUrl[0] = '\0'; // Reset URL để không chạy lại
    if (_otaMutex) xSemaphoreGive(_otaMutex);
    
    if (url[0] != '\0') {
        performHttpOta(url, reqId, md5);
        _otaInProgress = false;
    }
}

// ================== Perform HTTP OTA ==================
void OtaService::performHttpOta(const char* url, const char* requestId, const char* expectedMd5) {
    Serial.printf("[OTA] Starting download from: %s\n", url);
    
    if (_mqttService) {
        _mqttService->publishOtaAck(requestId, true, "Starting OTA", 0);
    }
    
    HTTPClient http;
    http.begin(url);
    http.setTimeout(60000); // 60s timeout
    
    int httpCode = http.GET();
    
    if (httpCode != HTTP_CODE_OK) {
        String httpErr = HTTPClient::errorToString(httpCode);
        Serial.printf("[OTA] HTTP error: %d (%s)\n", httpCode, httpErr.c_str());
        char errMsg[128];
        snprintf(errMsg, sizeof(errMsg), "HTTP error: %d (%s)", httpCode, httpErr.c_str());
        if (_mqttService) {
            _mqttService->publishOtaAck(requestId, false, errMsg, 0);
        }
        http.end();
        return;
    }
    
    int contentLength = http.getSize();
    if (contentLength <= 0) {
        Serial.println("[OTA] Invalid content length");
        if (_mqttService) {
            _mqttService->publishOtaAck(requestId, false, "Invalid firmware size", 0);
        }
        http.end();
        return;
    }
    
    Serial.printf("[OTA] Firmware size: %d bytes\n", contentLength);
    if (_mqttService) {
        _mqttService->publishOtaAck(requestId, true, "Downloading", 5);
    }
    
    // Bắt đầu update
    if (!Update.begin(contentLength)) {
        Serial.printf("[OTA] Not enough space: %s\n", Update.errorString());
        if (_mqttService) {
            _mqttService->publishOtaAck(requestId, false, Update.errorString(), 0);
        }
        http.end();
        return;
    }
    
    // Set MD5 nếu có
    if (expectedMd5 && strlen(expectedMd5) == 32) {
        Update.setMD5(expectedMd5);
        Serial.printf("[OTA] MD5 checksum: %s\n", expectedMd5);
    }
    
    WiFiClient* stream = http.getStreamPtr();
    uint8_t buff[1024] = {0};
    int written = 0;
    int lastProgress = 0;
    
    while (http.connected() && written < contentLength) {
        size_t available = stream->available();
        if (available) {
            int readBytes = stream->readBytes(buff, min(available, sizeof(buff)));
            int writeBytes = Update.write(buff, readBytes);
            
            if (writeBytes != readBytes) {
                Serial.println("[OTA] Write error");
                if (_mqttService) {
                    _mqttService->publishOtaAck(requestId, false, "Flash write error", lastProgress);
                }
                Update.abort();
                http.end();
                return;
            }
            
            written += writeBytes;
            
            // Hiển thị và gửi tiến độ mỗi 10%
            int progress = (written * 100) / contentLength;
            if (progress / 10 > lastProgress / 10) {
                Serial.printf("[OTA] Progress: %d%%\n", progress);
                if (_mqttService) {
                    _mqttService->publishOtaAck(requestId, true, "Downloading", progress);
                }
                lastProgress = progress;
            }
            
            // Nhấp nháy LED
            if (_ledPin > 0) {
                digitalWrite(_ledPin, (written / 1024) % 2);
            }
        }
        vTaskDelay(1);
    }
    
    http.end();
    
    if (written != contentLength) {
        Serial.printf("[OTA] Download incomplete: %d/%d\n", written, contentLength);
        Update.abort();
        if (_mqttService) {
            _mqttService->publishOtaAck(requestId, false, "Download incomplete", lastProgress);
        }
        return;
    }
    
    // Kết thúc update và verify
    if (!Update.end(true)) {
        Serial.printf("[OTA] Update failed: %s\n", Update.errorString());
        if (_mqttService) {
            _mqttService->publishOtaAck(requestId, false, Update.errorString(), 100);
        }
        return;
    }
    
    Serial.println("[OTA] Update successful! Restarting...");
    if (_mqttService) {
        _mqttService->publishOtaAck(requestId, true, "Update complete, restarting", 100);
    }
    
    delay(1000); // Đợi ACK được gửi đi
    ESP.restart();
}

