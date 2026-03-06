#ifndef NETWORK_SERVICE_H
#define NETWORK_SERVICE_H

#include "ConfigManager.h"
#include "MqttService.h"
#include <WiFiManager.h>

#define RESET_BUTTON_PIN 16  // GPIO 16 - an toàn cho ESP32-S3
#define RESET_HOLD_TIME 5000  // 5 seconds in milliseconds

// ================== FSM: Button Reset States ==================
enum class ButtonState {
  IDLE,       // Không nhấn
  PRESSED,    // Vừa nhấn, bắt đầu đếm
  HOLDING,    // Đang giữ, chờ đủ thời gian
  TRIGGERED   // Đủ thời gian, thực hiện reset
};

class NetworkService {
public:
  NetworkService(ConfigManager *config, MqttService *mqtt);
  void begin();
  void loop();

private:
  void checkResetButton();
  void resetWiFiSettings();

  ConfigManager *_config;
  MqttService *_mqtt;

  // FSM state cho nút reset
  ButtonState _buttonState = ButtonState::IDLE;
  unsigned long _buttonPressStart = 0;
};

#endif
