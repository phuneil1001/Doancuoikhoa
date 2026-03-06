#include <Arduino.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/semphr.h>

#include <IRremoteESP8266.h>
#include <IRrecv.h>
#include <IRsend.h>
#include <IRutils.h>
#include <IRac.h>
#include <ir_Kelon.h>

#include "AppConfig.h"
#include "AppTypes.h"
#include "ConfigManager.h"
#include "MqttService.h"
#include "NetworkService.h"
#include "OtaService.h"
#include "VoiceDemoService.h"

// ================== Cáº¥u hÃ¬nh nhanh ==================


// Pin pháº§n cá»©ng
#define IR_RECV_PIN 14 //
#define IR_SEND_PIN 12 // ChÃ¢n gá»­i IR
#define LED_PIN 4
// LÆ°u Ã½: RESET_BUTTON_PIN Ä‘ang Ä‘áº·t lÃ  15 trong NetworkService.h
// => IR_SEND_PIN trÃ¹ng RESET_BUTTON_PIN, nÃªn Ä‘á»•i 1 trong 2 Ä‘á»ƒ trÃ¡nh xung Ä‘á»™t.

// Tham sá»‘ há»‡ thá»‘ng
#define CMD_QUEUE_SIZE 10
#define LEARN_TIMEOUT_MS 30000
#define IR_RECV_BUF_SIZE 1024
#define IR_RECV_TIMEOUT_MS 30

// ================== Biáº¿n toÃ n cá»¥c ==================
ConfigManager configManager;
MqttService mqttService(&configManager);
NetworkService networkService(&configManager, &mqttService);
OtaService otaService;
VoiceDemoService voiceService;

IRsend irSend(IR_SEND_PIN);
IRac irAc(IR_SEND_PIN);
IRKelon168Ac irKelon168(IR_SEND_PIN);
IRrecv irRecv(IR_RECV_PIN, IR_RECV_BUF_SIZE, IR_RECV_TIMEOUT_MS);
decode_results irResults;

QueueHandle_t cmdQueue = nullptr;

// FSM states
volatile LearnState learnState = LearnState::LEARN_DISABLED;
volatile SystemState systemState = SystemState::BOOTING;

char learnRequestId[40] = {0};
char learnCommandKey[64] = {0};
SemaphoreHandle_t learnMutex = nullptr;

// ================== Task: NetTask ==================
// NetTask:
// - Khoi tao MQTT client.
// - Lap vong xu ly Wi-Fi/MQTT va nut reset Wi-Fi.
// - Chay lien tuc tren mot core rieng.
// - Tu dong ket noi lai WiFi khi mat ket noi.
void NetTask(void *parameter) {
  mqttService.begin();
  
  bool wasWifiConnected = false;
  bool wasMqttConnected = false;
  unsigned long lastWifiReconnectAttempt = 0;
  unsigned long lastMqttStatusPrint = 0;
  const unsigned long wifiReconnectInterval = 5000; // 5 giÃ¢y giá»¯a cÃ¡c láº§n thá»­ káº¿t ná»‘i WiFi
  const unsigned long mqttStatusPrintInterval = 3000; // 3 giÃ¢y giá»¯a cÃ¡c láº§n in tráº¡ng thÃ¡i MQTT

  for (;;) {
    // Xá»­ lÃ½ web config + nÃºt reset Wi-Fi
    networkService.loop();

    bool isWifiConnected = (WiFi.status() == WL_CONNECTED);
    bool isMqttConnected = mqttService.isConnected();

    // ===== Xá»­ lÃ½ WiFi =====
    // PhÃ¡t hiá»‡n máº¥t káº¿t ná»‘i WiFi
    if (wasWifiConnected && !isWifiConnected) {
      Serial.println("[WiFi] Mat ket noi!");
    }

    // Xá»­ lÃ½ káº¿t ná»‘i láº¡i WiFi
    if (!isWifiConnected) {
      if (millis() - lastWifiReconnectAttempt >= wifiReconnectInterval) {
        Serial.println("[WiFi] Dang cho ket noi WiFi...");
        WiFi.reconnect();
        lastWifiReconnectAttempt = millis();
      }
    } else if (!wasWifiConnected && isWifiConnected) {
      // Vá»«a káº¿t ná»‘i láº¡i WiFi thÃ nh cÃ´ng
      Serial.println("[WiFi] Da ket noi lai thanh cong!");
      Serial.print("[WiFi] Dia chi IP: ");
      Serial.println(WiFi.localIP());
    }

    // ===== Xá»­ lÃ½ MQTT =====
    // PhÃ¡t hiá»‡n máº¥t káº¿t ná»‘i MQTT (chá»‰ khi WiFi váº«n cÃ²n káº¿t ná»‘i)
    if (wasMqttConnected && !isMqttConnected && isWifiConnected) {
      Serial.println("[MQTT] Mat ket noi!");
    }

    // In tráº¡ng thÃ¡i MQTT má»—i 3 giÃ¢y náº¿u máº¥t káº¿t ná»‘i
    if (isWifiConnected && !isMqttConnected) {
      if (millis() - lastMqttStatusPrint >= mqttStatusPrintInterval) {
        Serial.println("[MQTT] Dang cho ket noi MQTT...");
        lastMqttStatusPrint = millis();
      }
    } else if (!wasMqttConnected && isMqttConnected) {
      // Vá»«a káº¿t ná»‘i láº¡i MQTT thÃ nh cÃ´ng
      Serial.println("[MQTT] Da ket noi lai thanh cong!");
    }

    // Cáº­p nháº­t tráº¡ng thÃ¡i trÆ°á»›c Ä‘Ã³
    wasWifiConnected = isWifiConnected;
    wasMqttConnected = isMqttConnected;

    // MQTT loop
    if (isWifiConnected) {
      mqttService.loop();
    }

    vTaskDelay(50 / portTICK_PERIOD_MS);
  }
}

namespace {
stdAc::opmode_t parseAcMode(const char *mode, const bool hasModeValue,
                            const int16_t modeValue) {
  if (!mode || strlen(mode) == 0) {
    if (hasModeValue) {
      switch (modeValue) {
      case 1:
        return stdAc::opmode_t::kCool;
      case 2:
        return stdAc::opmode_t::kHeat;
      case 3:
        return stdAc::opmode_t::kDry;
      case 4:
        return stdAc::opmode_t::kFan;
      case 0:
      default:
        return stdAc::opmode_t::kAuto;
      }
    }
    return stdAc::opmode_t::kAuto;
  }
  String modeText = String(mode);
  modeText.trim();
  modeText.toLowerCase();

  // Full-state presets may expose protocol-specific names.
  if (modeText == "dehumidify" || modeText == "auto_dehumidify" ||
      modeText == "dry_cool" || modeText == "condensation_control" ||
      modeText == "quick_laundry" || modeText == "condensation" ||
      modeText == "sleep_mode") {
    return stdAc::opmode_t::kDry;
  }
  if (modeText == "ventilate" || modeText == "recycle") {
    return stdAc::opmode_t::kFan;
  }
  if (modeText == "smart") {
    return stdAc::opmode_t::kAuto;
  }

  return IRac::strToOpmode(modeText.c_str(), stdAc::opmode_t::kAuto);
}

stdAc::fanspeed_t parseAcFan(const char *fan, const bool hasFanValue,
                             const int16_t fanValue) {
  if (!fan || strlen(fan) == 0) {
    if (hasFanValue) {
      switch (fanValue) {
      case 0:
        return stdAc::fanspeed_t::kAuto;
      case 1:
        return stdAc::fanspeed_t::kLow;
      case 2:
        return stdAc::fanspeed_t::kMedium;
      case 3:
        return stdAc::fanspeed_t::kHigh;
      case 4:
      case 5:
        return stdAc::fanspeed_t::kMax;
      case 458:  // 20%
        return stdAc::fanspeed_t::kMin;
      case 276:  // 40%
        return stdAc::fanspeed_t::kLow;
      case 158:  // 60%
        return stdAc::fanspeed_t::kMedium;
      case 104:  // 80%
        return stdAc::fanspeed_t::kHigh;
      case 114:  // 100%
        return stdAc::fanspeed_t::kMax;
      default:
        return stdAc::fanspeed_t::kAuto;
      }
    }
    return stdAc::fanspeed_t::kAuto;
  }
  String fanText = String(fan);
  fanText.toLowerCase();
  if (fanText == "auto0" || fanText == "auto2") return stdAc::fanspeed_t::kAuto;
  if (fanText == "med") return stdAc::fanspeed_t::kMedium;
  if (fanText == "quiet" || fanText == "silent" || fanText == "lowest" ||
      fanText == "min" || fanText == "20pct") {
    return stdAc::fanspeed_t::kMin;
  }
  if (fanText == "lower" || fanText == "40pct") {
    return stdAc::fanspeed_t::kLow;
  }
  if (fanText == "60pct") {
    return stdAc::fanspeed_t::kMedium;
  }
  if (fanText == "80pct") {
    return stdAc::fanspeed_t::kHigh;
  }
  if (fanText == "turbo" || fanText == "highest" || fanText == "max" ||
      fanText == "real_max" || fanText == "100pct") {
    return stdAc::fanspeed_t::kMax;
  }
  return IRac::strToFanspeed(fanText.c_str(), stdAc::fanspeed_t::kAuto);
}

stdAc::swingv_t parseAcSwingV(const char *swingV) {
  if (!swingV || strlen(swingV) == 0) return stdAc::swingv_t::kOff;
  return IRac::strToSwingV(swingV, stdAc::swingv_t::kOff);
}

stdAc::swingh_t parseAcSwingH(const char *swingH) {
  if (!swingH || strlen(swingH) == 0) return stdAc::swingh_t::kOff;
  return IRac::strToSwingH(swingH, stdAc::swingh_t::kOff);
}

bool isPowerOffKey(const char *commandKey) {
  if (!commandKey || strlen(commandKey) == 0) return false;
  String key = String(commandKey);
  key.toLowerCase();
  return key == "power_off" || key == "off" || key == "turn_off";
}

bool parseKelon168Toggle(const char *value, const bool fallback) {
  if (!value || strlen(value) == 0) return fallback;
  String text = String(value);
  text.trim();
  text.toLowerCase();
  if (text == "0" || text == "off" || text == "false" || text == "no" ||
      text == "disabled" || text == "stop") {
    return false;
  }
  if (text == "1" || text == "on" || text == "true" || text == "yes" ||
      text == "enabled" || text == "auto" || text == "swing") {
    return true;
  }
  return fallback;
}

uint8_t clampKelon168Value(const int16_t value, const int16_t minValue,
                           const int16_t maxValue) {
  int16_t clamped = value;
  if (clamped < minValue) clamped = minValue;
  if (clamped > maxValue) clamped = maxValue;
  return static_cast<uint8_t>(clamped);
}

bool isAcStateIracUnsupportedProtocol(const decode_type_t type) {
  switch (type) {
  case BLUESTARHEAVY:
  case CARRIER_AC128:
  case CARRIER_AC84:
  case DAIKIN200:
  case DAIKIN312:
  case HITACHI_AC2:
  case HITACHI_AC3:
  case KELON168:
  case MWM:
  case SANYO_AC152:
  case TCL96AC:
    return true;
  default:
    return false;
  }
}

bool hasAcProtocolFallbackPayload(const CommandMsg &cmd) {
  return cmd.nbits > 0 || cmd.value != 0 || cmd.address != 0 || cmd.command != 0;
}
}  // namespace

// ================== Task: IrTxTask ==================
// IrTxTask:
// - Nhan CommandMsg tu queue (MQTT /cmd/send).
// - Dispatch lenh IR (hien chi demo.power).
// - Gui ACK ve MQTT (thanh cong/that bai).
void IrTxTask(void *parameter) {
  for (;;) {
    CommandMsg cmd = {};
    if (xQueueReceive(cmdQueue, &cmd, portMAX_DELAY) == pdTRUE) {
      bool ok = false;
      const char *error = nullptr;

      if (cmd.isRaw && cmd.rawData != nullptr) {
        if (cmd.rawData->size() > 0) {
          const uint16_t freqKhz =
              (cmd.freqKhz >= 20 && cmd.freqKhz <= 80) ? cmd.freqKhz : 38;
          uint16_t repeat = cmd.repeat;
          if (repeat > 20) repeat = 20;
          for (uint16_t i = 0; i <= repeat; i++) {
            irSend.sendRaw(cmd.rawData->data(), cmd.rawData->size(), freqKhz);
            if (i < repeat) delay(40);
          }
          ok = true;
        } else {
          error = "raw_data empty";
        }
        delete cmd.rawData;
      } else if (cmd.hasProtocol && cmd.type != UNKNOWN) {
        if (cmd.hasAcState) {
          bool powerOn = !isPowerOffKey(cmd.commandKey);
          if (cmd.hasPower) {
            powerOn = cmd.powerOn;
          }
          const stdAc::opmode_t mode =
              parseAcMode(cmd.mode, cmd.hasModeValue, cmd.modeValue);
          const stdAc::fanspeed_t fan =
              parseAcFan(cmd.fan, cmd.hasFanValue, cmd.fanValue);
          if (cmd.type == KELON168) {
            irKelon168.stateReset();
            irKelon168.setPower(powerOn);

            uint8_t kelonMode = IRKelon168Ac::convertMode(mode);
            if (cmd.hasModeValue) {
              kelonMode = clampKelon168Value(
                  cmd.modeValue, kKelon168ModeHeat, kKelon168ModeFan);
            }
            irKelon168.setMode(kelonMode);

            uint8_t kelonFan = IRKelon168Ac::convertFan(fan);
            if (cmd.hasFanValue) {
              kelonFan = clampKelon168Value(
                  cmd.fanValue, kKelon168FanAuto, kKelon168FanMax);
            }
            irKelon168.setFan(kelonFan);

            int16_t tempC = cmd.tempC > 0 ? cmd.tempC : 24;
            if (tempC < kKelon168MinTemp) tempC = kKelon168MinTemp;
            if (tempC > kKelon168MaxTemp) tempC = kKelon168MaxTemp;
            irKelon168.setTemp(static_cast<uint8_t>(tempC));

            if (cmd.hasSleepBool) {
              irKelon168.setSleep(cmd.sleepOn);
            } else if (cmd.sleepMinutes >= 0) {
              irKelon168.setSleep(true);
            }
            irKelon168.setSuper(cmd.turbo);
            irKelon168.setLight(cmd.light);

            const bool hasSwingField =
                cmd.swingV[0] != '\0' || cmd.swingH[0] != '\0';
            if (hasSwingField) {
              const bool swingOn = cmd.swingV[0] != '\0'
                                       ? parseKelon168Toggle(cmd.swingV, true)
                                       : parseKelon168Toggle(cmd.swingH, true);
              irKelon168.setSwing(swingOn);
            }

            int16_t commandCode = -1;
            if (cmd.hasCmdCode) {
              commandCode = cmd.cmdCode;
            } else if (cmd.hasButtonCode) {
              commandCode = cmd.buttonCode;
            } else if (cmd.command > 0) {
              commandCode = static_cast<int16_t>(cmd.command);
            }
            if (commandCode >= 0) {
              irKelon168.setCommand(clampKelon168Value(commandCode, 0, 0x1F));
            }

            uint16_t repeat = cmd.repeat;
            if (repeat > 20) repeat = 20;
            irKelon168.send(repeat);
            ok = true;
          } else if (isAcStateIracUnsupportedProtocol(cmd.type)) {
            const uint16_t repeat = cmd.repeat > 20 ? 20 : cmd.repeat;
            uint16_t nbits = cmd.nbits;
            if (nbits == 0) {
              nbits = IRsend::defaultBits(cmd.type);
            }

            // Fallback for protocols that have AC state but are not handled by IRac.
            if (hasAcProtocolFallbackPayload(cmd) && nbits > 0 && nbits <= 64) {
              ok = irSend.send(cmd.type, cmd.value, nbits, repeat);
            }
            if (!ok) {
              error = "AC state unsupported by IRac; use value/nbits<=64 or send_raw";
            }
          } else {
            const stdAc::swingv_t swingV = parseAcSwingV(cmd.swingV);
            const stdAc::swingh_t swingH = parseAcSwingH(cmd.swingH);
            const float tempC = cmd.tempC > 0 ? cmd.tempC : 24;
            int16_t sleepMinutes = cmd.sleepMinutes;
            if (cmd.hasSleepBool) {
              if (!cmd.sleepOn) {
                sleepMinutes = -1;
              } else if (sleepMinutes < 0) {
                sleepMinutes = 0;
              }
            }
            ok = irAc.sendAc(
                cmd.type,
                -1,
                powerOn,
                mode,
                tempC,
                true,
                fan,
                swingV,
                swingH,
                cmd.quiet,
                cmd.turbo,
                cmd.econo,
                cmd.light,
                cmd.filter,
                cmd.clean,
                false,
                sleepMinutes,
                -1);
            if (!ok) {
              error = "AC state send not supported";
            }
          }
        } else {
          switch (cmd.type) {
          case NEC:
            irSend.sendNEC(cmd.value, cmd.nbits > 0 ? cmd.nbits : 32);
            ok = true;
            break;
          case SONY:
            irSend.sendSony(cmd.value, cmd.nbits > 0 ? cmd.nbits : 12);
            ok = true;
            break;
          case PANASONIC:
            irSend.sendPanasonic(cmd.address, cmd.value);
            ok = true;
            break;
          case LG:
            irSend.sendLG(cmd.value, cmd.nbits > 0 ? cmd.nbits : 28);
            ok = true;
            break;
          case LG2:
            irSend.sendLG2(cmd.value, cmd.nbits > 0 ? cmd.nbits : 28);
            ok = true;
            break;
          case SAMSUNG:
            irSend.sendSAMSUNG(cmd.value, cmd.nbits > 0 ? cmd.nbits : 32);
            ok = true;
            break;
          case SAMSUNG36:
            irSend.sendSamsung36(cmd.address, cmd.value);
            ok = true;
            break;
          case JVC:
            irSend.sendJVC(cmd.value, cmd.nbits > 0 ? cmd.nbits : 16);
            ok = true;
            break;
          case SHARP:
            irSend.sendSharpRaw(cmd.value, cmd.nbits > 0 ? cmd.nbits : 15);
            ok = true;
            break;
          case DENON:
            irSend.sendDenon(cmd.value, cmd.nbits > 0 ? cmd.nbits : 15);
            ok = true;
            break;
          case PIONEER:
            irSend.sendPioneer(cmd.value, cmd.nbits > 0 ? cmd.nbits : 64);
            ok = true;
            break;
          case SANYO:
            irSend.sendSanyoLC7461(cmd.address, cmd.command);
            ok = true;
            break;
          case MITSUBISHI:
            irSend.sendMitsubishi(cmd.value, cmd.nbits > 0 ? cmd.nbits : 16);
            ok = true;
            break;
          case MITSUBISHI2:
            irSend.sendMitsubishi2(cmd.value, cmd.nbits > 0 ? cmd.nbits : 16);
            ok = true;
            break;
          case RC5:
            irSend.sendRC5(cmd.value, cmd.nbits > 0 ? cmd.nbits : 12);
            ok = true;
            break;
          case RC6:
            irSend.sendRC6(cmd.value, cmd.nbits > 0 ? cmd.nbits : 20);
            ok = true;
            break;
          case DISH:
            irSend.sendDISH(cmd.value, cmd.nbits > 0 ? cmd.nbits : 16);
            ok = true;
            break;
          case WHYNTER:
            irSend.sendWhynter(cmd.value, cmd.nbits > 0 ? cmd.nbits : 32);
            ok = true;
            break;
          case NIKAI:
            irSend.sendNikai(cmd.value, cmd.nbits > 0 ? cmd.nbits : 24);
            ok = true;
            break;
          case MAGIQUEST:
            irSend.sendMagiQuest(cmd.value, cmd.nbits > 0 ? cmd.nbits : 56);
            ok = true;
            break;
          case LASERTAG:
            irSend.sendLasertag(cmd.value, cmd.nbits > 0 ? cmd.nbits : 13);
            ok = true;
            break;
          case COOLIX: {
            uint16_t repeat = cmd.repeat;
            if (repeat > 20) repeat = 20;
            if (repeat == 0) repeat = kCoolixDefaultRepeat;
            irSend.sendCOOLIX(cmd.value, cmd.nbits > 0 ? cmd.nbits : 24, repeat);
            ok = true;
            break;
          }
          default: {
            const uint16_t repeat = cmd.repeat > 20 ? 20 : cmd.repeat;
            const uint16_t nbits =
                cmd.nbits > 0 ? cmd.nbits : IRsend::defaultBits(cmd.type);
            ok = nbits > 0 && irSend.send(cmd.type, cmd.value, nbits, repeat);
            if (!ok) {
              error = "Protocol not supported";
            }
            break;
          }
          }
        }
      } else if (strcmp(cmd.commandKey, "demo.power") == 0) {
        // MÃ£ NEC demo (TV Samsung thÆ°á»ng dÃ¹ng 0x20DF10EF)
        irSend.sendNEC(0x20DF10EF, 32);
        ok = true;
      } else {
        error = "Chua ho tro";
      }

      uint32_t ts = cmd.ts > 0 ? cmd.ts : (uint32_t)(millis() / 1000);
      mqttService.publishAck(cmd.requestId, ok, error, ts);
    }
  }
}

// ================== Task: IrLearnTask ==================
// IrLearnTask:
// - FSM-based IR learning vá»›i cÃ¡c tráº¡ng thÃ¡i rÃµ rÃ ng.
// - Thu IR trong thá»i gian LEARN_TIMEOUT_MS.
// - Gá»­i káº¿t quáº£ há»c (protocol/bits/raw_data) vá» MQTT.
void IrLearnTask(void *parameter) {
  unsigned long learnStart = 0;

  for (;;) {
    switch (learnState) {
      case LearnState::LEARN_DISABLED:
        // Chá» Ä‘Æ°á»£c kÃ­ch hoáº¡t tá»« MQTT
        vTaskDelay(100 / portTICK_PERIOD_MS);
        break;

      case LearnState::WAITING:
        // Vá»«a chuyá»ƒn sang WAITING -> khá»Ÿi táº¡o
        if (learnStart == 0) {
          Serial.println("[IR] FSM: WAITING - Báº¯t Ä‘áº§u há»c IR...");
          irRecv.enableIRIn();
          learnStart = millis();
        }

        // Kiá»ƒm tra timeout
        if (millis() - learnStart >= LEARN_TIMEOUT_MS) {
          learnState = LearnState::TIMEOUT;
          break;
        }

        // Kiá»ƒm tra tÃ­n hiá»‡u IR
        if (irRecv.decode(&irResults)) {
          learnState = LearnState::RECEIVED;
        }

        vTaskDelay(10 / portTICK_PERIOD_MS);
        break;

      case LearnState::RECEIVED: {
        Serial.println("[IR] FSM: RECEIVED - Nháº­n Ä‘Æ°á»£c tÃ­n hiá»‡u!");

        // Copy requestId + commandKey an toÃ n
        char reqId[40] = {0};
        char cmdKey[64] = {0};
        if (learnMutex) xSemaphoreTake(learnMutex, portMAX_DELAY);
        strncpy(reqId, learnRequestId, sizeof(reqId) - 1);
        strncpy(cmdKey, learnCommandKey, sizeof(cmdKey) - 1);
        if (learnMutex) xSemaphoreGive(learnMutex);

        // LÆ°u raw data Ä‘áº§y Ä‘á»§
        std::vector<uint16_t> rawData;
        if (irResults.rawlen > 1) {
          rawData.reserve(irResults.rawlen - 1);
          for (uint16_t i = 1; i < irResults.rawlen; i++) {
            rawData.push_back(irResults.rawbuf[i] * RAWTICK);
          }
        }

        const String protoStr = typeToString(irResults.decode_type);
        mqttService.publishLearnResult(reqId, cmdKey, protoStr.c_str(), 
                                       irResults.bits, &rawData);

        irRecv.resume();
        // Cleanup vÃ  quay vá» DISABLED
        irRecv.disableIRIn();
        learnStart = 0;
        learnState = LearnState::LEARN_DISABLED;
        vTaskDelay(200 / portTICK_PERIOD_MS);
        break;
      }

      case LearnState::TIMEOUT:
        Serial.println("[IR] FSM: TIMEOUT - Háº¿t thá»i gian há»c IR");
        irRecv.disableIRIn();
        learnStart = 0;
        learnState = LearnState::LEARN_DISABLED;
        vTaskDelay(200 / portTICK_PERIOD_MS);
        break;

      case LearnState::CANCELLED:
        Serial.println("[IR] FSM: CANCELLED - Há»c IR bá»‹ há»§y");
        irRecv.disableIRIn();
        learnStart = 0;
        learnState = LearnState::LEARN_DISABLED;
        vTaskDelay(200 / portTICK_PERIOD_MS);
        break;
    }
  }
}

// ================== Task: SystemTask ==================
// SystemTask:
// - FSM-based quáº£n lÃ½ tráº¡ng thÃ¡i há»‡ thá»‘ng.
// - LED hiá»ƒn thá»‹ theo tráº¡ng thÃ¡i FSM.
// - KhÃ´ng reset cÆ°á»¡ng bá»©c khi máº¥t MQTT Ä‘á»ƒ giá»¯ voice offline luÃ´n hoáº¡t Ä‘á»™ng.
void SystemTask(void *parameter) {
  unsigned long lastStatus = 0;
  const unsigned long statusIntervalMs = 5000;
  const unsigned long netErrorTimeoutMs = 60000;  // 1 phút mất WiFi/MQTT -> ERROR
  bool netDisconnectTimerActive = false;
  unsigned long netDisconnectStart = 0;

  // Chuyá»ƒn tá»« BOOTING sang CONNECTING
  systemState = SystemState::CONNECTING;

  for (;;) {
    bool wifiOk = WiFi.status() == WL_CONNECTED;
    bool mqttOk = mqttService.isConnected();
    bool isOta = otaService.isInProgress();
    bool isLearning = (learnState != LearnState::LEARN_DISABLED);
    bool netDisconnected = (!wifiOk || !mqttOk);

    if (netDisconnected) {
      if (!netDisconnectTimerActive) {
        netDisconnectTimerActive = true;
        netDisconnectStart = millis();
        Serial.println("[SYS] Network disconnect detected, start 60s error timer");
      }
    } else if (netDisconnectTimerActive) {
      Serial.printf("[SYS] Network restored after %lu ms\n",
                    millis() - netDisconnectStart);
      netDisconnectTimerActive = false;
      netDisconnectStart = 0;
    }

    bool netDisconnectedTooLong =
        netDisconnectTimerActive &&
        (millis() - netDisconnectStart >= netErrorTimeoutMs);

    // ================== FSM: Cáº­p nháº­t tráº¡ng thÃ¡i há»‡ thá»‘ng ==================
    SystemState prevState = systemState;
    
    if (netDisconnectedTooLong) {
      systemState = SystemState::ERROR;
    } else if (isOta) {
      systemState = SystemState::OTA_UPDATE;
    } else if (isLearning) {
      systemState = SystemState::LEARNING;
    } else if (netDisconnected) {
      systemState = SystemState::CONNECTING;
    } else {
      systemState = SystemState::RUNNING;
    }

    // Log khi chuyá»ƒn tráº¡ng thÃ¡i
    if (prevState != systemState) {
      Serial.printf("[SYS] FSM: State changed -> %d\n", (int)systemState);
    }

    // ================== FSM: LED theo tráº¡ng thÃ¡i ==================
    switch (systemState) {
      case SystemState::BOOTING:
        // Nháº¥p nhÃ¡y pattern Ä‘áº·c biá»‡t khi boot
        digitalWrite(LED_PIN, (millis() / 200) % 2);
        break;

      case SystemState::CONNECTING:
        // Nháº¥p nhÃ¡y cháº­m khi Ä‘ang káº¿t ná»‘i
        digitalWrite(LED_PIN, (millis() / 500) % 2);
        break;

      case SystemState::RUNNING:
        // LED sÃ¡ng liÃªn tá»¥c khi hoáº¡t Ä‘á»™ng bÃ¬nh thÆ°á»ng
        digitalWrite(LED_PIN, HIGH);
        break;

      case SystemState::LEARNING:
        // Nháº¥p nhÃ¡y nhanh khi há»c IR
        digitalWrite(LED_PIN, (millis() / 100) % 2);
        break;

      case SystemState::OTA_UPDATE:
        // Nháº¥p nhÃ¡y ráº¥t nhanh khi OTA
        digitalWrite(LED_PIN, (millis() / 50) % 2);
        break;

      case SystemState::ERROR:
        // Nhấp nháy chậm 2 giây/lần khi lỗi mạng kéo dài
        digitalWrite(LED_PIN, (millis() / 2000) % 2);
        break;
    }

    // ================== Heartbeat status ==================
    if (mqttOk && (millis() - lastStatus > statusIntervalMs)) {
      uint32_t ts = (uint32_t)(millis() / 1000);
      mqttService.publishStatus(wifiOk, mqttOk, ts);
      lastStatus = millis();
    }

    vTaskDelay(100 / portTICK_PERIOD_MS);
  }
}

// ================== Task: OtaTask ==================
// OtaTask:
// - Kiem tra co yeu cau OTA khong (tu MQTT /cmd/ota).
// - Download firmware tu URL va cap nhat.
void OtaTask(void *parameter) {
  for (;;) {
    otaService.loop();
    vTaskDelay(500 / portTICK_PERIOD_MS);
  }
}

// ================== Task: VoiceTask ==================
// VoiceTask:
// - Chay nhan dang giong noi lien tuc.
// - Phat am thanh WAV va day command vao cmdQueue.
void VoiceTask(void *parameter) {
  for (;;) {
    voiceService.loop();
    vTaskDelay(5 / portTICK_PERIOD_MS);
  }
}

// setup():
// - Khoi tao Serial, GPIO, config, MQTT, queue, mutex.
// - Gan queue/learning state cho MqttService.
// - Khoi tao IR va Wi-Fi.
// - Tao cac task FreeRTOS chinh.
void setup() {
  Serial.begin(115200);

  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  configManager.begin();
  // Su dung deviceId tu chipid de tranh trung (auto unique).
  // Neu DEVICE_ID duoc dat khac rong thi se ghi de.
  String autoDeviceId = configManager.getDeviceId();
  if (DEVICE_ID[0] != '\0') {
    configManager.setDeviceId(DEVICE_ID);
    autoDeviceId = DEVICE_ID;
  }

  // Set MQTT config from code (no web-config)
  configManager.setMqttConfig(MQTT_HOST, MQTT_PORT, MQTT_USER, MQTT_PASS);

  mqttService.setDeviceId(autoDeviceId);

  // Queue + learning state
  cmdQueue = xQueueCreate(CMD_QUEUE_SIZE, sizeof(CommandMsg));
  learnMutex = xSemaphoreCreateMutex();

  mqttService.setCommandQueue(cmdQueue);
  mqttService.setLearningState(&learnState, learnRequestId,
                               learnCommandKey, learnMutex);

  // Khoi tao voice demo (neu loi se disable, firmware van chay)
  bool voiceReady = voiceService.begin(cmdQueue, &configManager);
  if (!voiceReady) {
    Serial.println("[VOICE] disabled");
  }
  
  // OTA service
  otaService.begin(&mqttService, LED_PIN);
  mqttService.setOtaService(&otaService);

  // Khoi tao IR
  irSend.begin();
  irKelon168.begin();

  // Khoi tao Wi-Fi (SSID/PASS in code)
  networkService.begin();

  // Tao 5 task chinh
  xTaskCreatePinnedToCore(NetTask, "NetTask", 8192, NULL, 1, NULL, 0);
  xTaskCreatePinnedToCore(IrTxTask, "IrTxTask", 4096, NULL, 2, NULL, 1);
  xTaskCreatePinnedToCore(IrLearnTask, "IrLearnTask", 6144, NULL, 1, NULL, 1);
  xTaskCreatePinnedToCore(SystemTask, "SystemTask", 4096, NULL, 1, NULL, 0);
  xTaskCreatePinnedToCore(OtaTask, "OtaTask", 8192, NULL, 1, NULL, 0);
  if (voiceReady) {
    xTaskCreatePinnedToCore(VoiceTask, "VoiceTask", 12288, NULL, 1, NULL, 1);
  }
}

// loop(): khong dung vong lap Arduino, huy task loop de giai phong.
void loop() { vTaskDelete(NULL); }
