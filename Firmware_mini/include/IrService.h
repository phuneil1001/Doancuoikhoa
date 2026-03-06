#ifndef IR_SERVICE_H
#define IR_SERVICE_H

#include <IRremoteESP8266.h>
#include <IRrecv.h>
#include <IRsend.h>
#include <IRutils.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include "AppTypes.h"

class IrService {
public:
    IrService(uint16_t recvPin, uint16_t sendPin);
    void begin();
    
    void setQueues(QueueHandle_t sendQ, QueueHandle_t recvQ);
    void loop();

private:
    uint16_t _recvPin;
    uint16_t _sendPin;
    IRrecv* _irRecv;
    IRsend* _irSend;
    decode_results _results;
    
    QueueHandle_t _irSendQueue;
    QueueHandle_t _irRecvQueue;
};

#endif
