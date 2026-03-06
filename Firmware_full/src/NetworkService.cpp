#include "NetworkService.h"

NetworkService::NetworkService(ConfigManager *config, MqttService *mqtt) {
  _config = config;
  _mqtt = mqtt;
}

void NetworkService::begin() {
  pinMode(RESET_BUTTON_PIN, INPUT_PULLUP);
  String id = _config->getDeviceId();
  WiFiManager wm;
  wm.setConfigPortalBlocking(true);
  wm.setConfigPortalTimeout(0);  // 0 = never timeout, keep AP until configured
  wm.setConnectTimeout(10);
  if (!wm.autoConnect(("SmartIR_" + id).c_str(), "12345678")) {
    Serial.println(
        "[WiFi] AutoConnect failed. Continue offline mode for local voice control.");
  } else {
    Serial.println("[WiFi] AutoConnect success.");
  }
}

void NetworkService::loop() {
  checkResetButton();
}

void NetworkService::checkResetButton() {
  bool isPressed = (digitalRead(RESET_BUTTON_PIN) == LOW);

  switch (_buttonState) {
    case ButtonState::IDLE:
      if (isPressed) {
        _buttonState = ButtonState::PRESSED;
        _buttonPressStart = millis();
        Serial.println("[BTN] Reset button pressed, hold 5s to reset WiFi...");
      }
      break;

    case ButtonState::PRESSED:
      if (!isPressed) {
        // Thả sớm -> quay về IDLE
        _buttonState = ButtonState::IDLE;
        Serial.println("[BTN] Released early, cancelled");
      } else {
        // Vẫn đang giữ -> chuyển sang HOLDING
        _buttonState = ButtonState::HOLDING;
      }
      break;

    case ButtonState::HOLDING:
      if (!isPressed) {
        // Thả giữa chừng -> quay về IDLE
        _buttonState = ButtonState::IDLE;
        Serial.println("[BTN] Released, cancelled");
      } else if (millis() - _buttonPressStart >= RESET_HOLD_TIME) {
        // Đủ thời gian -> TRIGGERED
        _buttonState = ButtonState::TRIGGERED;
        Serial.println("[BTN] Hold time reached, triggering reset...");
      }
      break;

    case ButtonState::TRIGGERED:
      resetWiFiSettings();
      _buttonState = ButtonState::IDLE;  // Reset state (dù ESP sẽ restart)
      break;
  }
}

void NetworkService::resetWiFiSettings() {
  Serial.println("Resetting WiFi settings...");

  WiFiManager wm;
  wm.resetSettings();

  Serial.println("WiFi settings cleared. Restarting...");
  delay(1000);
  ESP.restart();
}
