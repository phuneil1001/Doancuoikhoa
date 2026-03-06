#include "IrService.h"
#include <Arduino.h>
#include <IRutils.h>

IrService::IrService(uint16_t recvPin, uint16_t sendPin) {
  _recvPin = recvPin;
  _sendPin = sendPin;
  // Tao bo thu/phat IR
  _irRecv = new IRrecv(recvPin);
  _irSend = new IRsend(sendPin);
}

void IrService::begin() {
  // Bat thu va khoi tao phat IR
  _irRecv->enableIRIn();
  _irSend->begin();
}

void IrService::setQueues(QueueHandle_t sendQ, QueueHandle_t recvQ) {
  // Gan queue gui lenh va queue nhan su kien IR
  _irSendQueue = sendQ;
  _irRecvQueue = recvQ;
}

void IrService::loop() {
  IrCommand cmd;
  // 1) Neu co lenh gui IR tu queue thi phat
  if (xQueueReceive(_irSendQueue, &cmd, 0) == pdTRUE) {
    if (cmd.isRaw && cmd.rawData != nullptr) {
      // Gui raw data, xong thi giai phong
      uint16_t repeat = cmd.repeat;
      if (repeat > 20) repeat = 20;
      for (uint16_t i = 0; i <= repeat; i++) {
        _irSend->sendRaw(cmd.rawData->data(), cmd.rawData->size(), 38);
        if (i < repeat) delay(40);
      }
      delete cmd.rawData;
    } else {
      switch (cmd.type) {
      case NEC:
        _irSend->sendNEC(cmd.value, cmd.nbits);
        break;
      case SONY:
        _irSend->sendSony(cmd.value, cmd.nbits);
        break;
      case PANASONIC:
        _irSend->sendPanasonic(cmd.address, cmd.value);
        break;
      case LG:
        _irSend->sendLG(cmd.value, cmd.nbits);
        break;
      case COOLIX: {
        uint16_t repeat = cmd.repeat;
        if (repeat > 20) repeat = 20;
        if (repeat == 0) repeat = kCoolixDefaultRepeat;
        _irSend->sendCOOLIX(cmd.value, cmd.nbits > 0 ? cmd.nbits : 24, repeat);
        break;
      }
      // case SAMSUNG: _irSend->sendSamsung(cmd.value, cmd.nbits); break;
      default:
        Serial.println("Protocol not supported in generic dispatcher (yet)");
        break;
      }
    }

    // Sau khi gui, bat lai thu IR
    _irRecv->enableIRIn();
  }

  // 2) Thu IR va day su kien vao queue
  if (_irRecv->decode(&_results)) {
    serialPrintUint64(_results.value, HEX);
    Serial.print(" (");
    Serial.print(_results.bits);
    Serial.print(" bits) Protocol: ");
    Serial.println(typeToString(_results.decode_type));

    if (_results.rawlen > 1) {
      Serial.print("RawData[");
      Serial.print(_results.rawlen - 1);
      Serial.print("]: {");
      for (uint16_t i = 1; i < _results.rawlen; i++) {
        Serial.print(_results.rawbuf[i] * RAWTICK);
        if (i < _results.rawlen - 1)
          Serial.print(", ");
      }
      Serial.println("}");
    }
    // -------------------

    if (!_results.overflow) {
      IrEvent evt;
      evt.type = _results.decode_type;
      evt.value = _results.value;
      evt.nbits = _results.bits;
      evt.address = _results.address;
      evt.command = _results.command;

      if (_results.rawlen > 1) {
        // Luu raw data vao vector de gui sang task khac
        evt.rawData = new std::vector<uint16_t>();
        for (uint16_t i = 1; i < _results.rawlen; i++) {
          evt.rawData->push_back(_results.rawbuf[i] * RAWTICK);
        }

        Serial.print("Raw Len: ");
        Serial.println(evt.rawData->size());
      } else {
        evt.rawData = nullptr;
      }

      xQueueSend(_irRecvQueue, &evt, 0);
    }
    // San sang nhan tiep
    _irRecv->resume();
  }
}
