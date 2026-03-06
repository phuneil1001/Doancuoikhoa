#ifndef APP_TYPES_H
#define APP_TYPES_H

#include <Arduino.h>
#include <IRremoteESP8266.h>
#include <vector>

// ================== FSM: System States ==================
enum class SystemState {
  BOOTING,      // Đang khởi động
  CONNECTING,   // Đang kết nối WiFi/MQTT
  RUNNING,      // Hoạt động bình thường
  LEARNING,     // Đang học IR
  OTA_UPDATE,   // Đang cập nhật OTA
  ERROR         // Có lỗi
};

// ================== FSM: IR Learn States ==================
enum class LearnState {
  LEARN_DISABLED,     // Không ở chế độ học
  WAITING,      // Đang chờ tín hiệu IR
  RECEIVED,     // Đã nhận được tín hiệu
  TIMEOUT,      // Hết thời gian chờ
  CANCELLED     // Bị hủy
};

struct IrCommand {
  decode_type_t type;
  uint64_t value;
  uint16_t nbits;
  uint16_t address;
  uint16_t command;
  uint16_t repeat;

  bool isRaw;
  std::vector<uint16_t> *rawData;
};

struct IrEvent {
  decode_type_t type;

  uint64_t value;
  uint16_t nbits;
  uint16_t address;
  uint16_t command;

  std::vector<uint16_t> *rawData;
};

// Gói lệnh tối thiểu cho task phát IR (theo yêu cầu MQTT)
struct CommandMsg {
  char requestId[40];
  char commandKey[64];
  uint32_t ts;
  // Optional protocol-based send
  bool hasProtocol;
  decode_type_t type;
  uint64_t value;
  uint16_t nbits;
  uint16_t address;
  uint16_t command;
  uint16_t repeat;
  uint16_t freqKhz;
  bool hasAcState;
  bool hasPower;
  bool powerOn;
  bool hasModeValue;
  int16_t modeValue;
  bool hasFanValue;
  int16_t fanValue;
  bool hasButtonCode;
  int16_t buttonCode;
  bool hasCmdCode;
  int16_t cmdCode;
  bool hasDisplayTemp;
  int16_t displayTemp;
  bool hasHumidity;
  int16_t humidity;
  bool hasFanSpecial;
  int16_t fanSpecial;
  bool hasPowerSpecial;
  int16_t powerSpecial;
  bool hasSpecial;
  int16_t special;
  bool hasSleepBool;
  bool sleepOn;
  int16_t tempC;
  char mode[32];
  char fan[24];
  char swingV[24];
  char swingH[24];
  bool quiet;
  bool turbo;
  bool econo;
  bool light;
  bool filter;
  bool clean;
  int16_t sleepMinutes;
  bool isRaw;
  std::vector<uint16_t> *rawData;
};

#endif
