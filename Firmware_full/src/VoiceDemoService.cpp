#include "VoiceDemoService.h"

#include <SPIFFS.h>
#include <AudioFileSourceSPIFFS.h>
#include <AudioGeneratorWAV.h>
#include <AudioOutputI2S.h>
#include <ArduinoJson.h>
#include <driver/i2s.h>
#include <freertos/task.h>
#include <phuneil-project-1_inferencing.h>
#include <climits>
#include <cstdlib>
#include <cstring>

#include "AppTypes.h"
#include "ConfigManager.h"

// Lock firmware build to the expected Edge Impulse deployment (model_v2).
static_assert(EI_CLASSIFIER_PROJECT_DEPLOY_VERSION == 21,
              "Firmware expects model_v2 deploy_version=21.");
static_assert(EI_CLASSIFIER_RAW_SAMPLE_COUNT == 16000,
              "Firmware expects model_v2 raw_sample_count=16000.");
static_assert(EI_CLASSIFIER_SLICES_PER_MODEL_WINDOW == 4,
              "Firmware expects 4 slices per model window.");
static_assert(EI_CLASSIFIER_SLICE_SIZE == 4000,
              "Firmware expects model_v2 slice_size=4000.");
static_assert(EI_CLASSIFIER_LABEL_COUNT == 5,
              "Firmware expects 5 classification labels.");

namespace {
constexpr i2s_port_t kMicI2sPort = I2S_NUM_1;

uint16_t clampVoiceRepeat(const uint16_t repeat) {
  return repeat > 20 ? 20 : repeat;
}

uint16_t clampVoiceFreqKhz(const uint16_t freqKhz) {
  return (freqKhz < 20 || freqKhz > 80) ? 38 : freqKhz;
}

bool parseVoiceBoolLike(const JsonVariantConst value, const bool fallback = false) {
  if (value.isNull()) return fallback;
  if (value.is<bool>()) return value.as<bool>();
  if (value.is<int>()) return value.as<int>() != 0;

  const char *raw = value.as<const char *>();
  if (!raw) return fallback;
  String text(raw);
  text.trim();
  text.toLowerCase();
  if (text == "1" || text == "true" || text == "on" || text == "yes" ||
      text == "enable" || text == "enabled") {
    return true;
  }
  if (text == "0" || text == "false" || text == "off" || text == "no" ||
      text == "disable" || text == "disabled") {
    return false;
  }
  return fallback;
}

bool parseVoiceBoolToken(const JsonVariantConst value, bool *result) {
  if (!result || value.isNull()) return false;
  if (value.is<bool>()) {
    *result = value.as<bool>();
    return true;
  }
  if (value.is<int>()) {
    const int numeric = value.as<int>();
    if (numeric == 0 || numeric == 1) {
      *result = numeric == 1;
      return true;
    }
    return false;
  }

  const char *raw = value.as<const char *>();
  if (!raw) return false;
  String text(raw);
  text.trim();
  text.toLowerCase();
  if (text == "1" || text == "true" || text == "on" || text == "yes" ||
      text == "enable" || text == "enabled") {
    *result = true;
    return true;
  }
  if (text == "0" || text == "false" || text == "off" || text == "no" ||
      text == "disable" || text == "disabled") {
    *result = false;
    return true;
  }
  return false;
}

bool parseVoiceIntLike(const JsonVariantConst value, int32_t *result) {
  if (!result || value.isNull()) return false;
  if (value.is<int32_t>()) {
    *result = value.as<int32_t>();
    return true;
  }
  if (value.is<uint32_t>()) {
    *result = static_cast<int32_t>(value.as<uint32_t>());
    return true;
  }
  if (value.is<int64_t>()) {
    *result = static_cast<int32_t>(value.as<int64_t>());
    return true;
  }
  if (value.is<uint64_t>()) {
    *result = static_cast<int32_t>(value.as<uint64_t>());
    return true;
  }
  if (value.is<float>() || value.is<double>()) {
    *result = static_cast<int32_t>(value.as<double>());
    return true;
  }

  const char *raw = value.as<const char *>();
  if (!raw) return false;
  String text(raw);
  text.trim();
  if (text.length() == 0) return false;

  char *end = nullptr;
  const long parsed = strtol(text.c_str(), &end, 0);
  if (end == text.c_str() || (end && *end != '\0')) return false;
  *result = static_cast<int32_t>(parsed);
  return true;
}

bool parseVoiceUint64Like(const JsonVariantConst value, uint64_t *result) {
  if (!result || value.isNull()) return false;
  if (value.is<uint64_t>()) {
    *result = value.as<uint64_t>();
    return true;
  }
  if (value.is<int64_t>()) {
    const int64_t numeric = value.as<int64_t>();
    if (numeric < 0) return false;
    *result = static_cast<uint64_t>(numeric);
    return true;
  }
  if (value.is<uint32_t>()) {
    *result = static_cast<uint64_t>(value.as<uint32_t>());
    return true;
  }
  if (value.is<int32_t>()) {
    const int32_t numeric = value.as<int32_t>();
    if (numeric < 0) return false;
    *result = static_cast<uint64_t>(numeric);
    return true;
  }

  const char *raw = value.as<const char *>();
  if (!raw) return false;
  String text(raw);
  text.trim();
  if (text.length() == 0) return false;

  char *end = nullptr;
  const unsigned long long parsed = strtoull(text.c_str(), &end, 0);
  if (end == text.c_str() || (end && *end != '\0')) return false;
  *result = static_cast<uint64_t>(parsed);
  return true;
}

int16_t clampVoiceInt16(const int32_t value) {
  if (value > INT16_MAX) return INT16_MAX;
  if (value < INT16_MIN) return INT16_MIN;
  return static_cast<int16_t>(value);
}

const char *readVoiceStringField(const JsonDocument &doc, const char *fieldA,
                                 const char *fieldB = nullptr) {
  if (fieldA != nullptr && !doc[fieldA].isNull()) {
    return doc[fieldA].as<const char *>();
  }
  if (fieldB != nullptr && !doc[fieldB].isNull()) {
    return doc[fieldB].as<const char *>();
  }
  return "";
}

decode_type_t voiceProtocolToType(String protocol) {
  protocol.trim();
  protocol.toUpperCase();
  String compact = protocol;
  compact.replace("_", "");
  compact.replace("-", "");
  compact.replace(" ", "");
  if (protocol == "NEC") return NEC;
  if (protocol == "SONY") return SONY;
  if (protocol == "PANASONIC") return PANASONIC;
  if (protocol == "LG") return LG;
  if (protocol == "LG2") return LG2;
  if (protocol == "SAMSUNG") return SAMSUNG;
  if (protocol == "SAMSUNG36") return SAMSUNG36;
  if (protocol == "JVC") return JVC;
  if (protocol == "SHARP") return SHARP;
  if (protocol == "DENON") return DENON;
  if (protocol == "PIONEER") return PIONEER;
  if (protocol == "SANYO") return SANYO;
  if (protocol == "MITSUBISHI") return MITSUBISHI;
  if (protocol == "MITSUBISHI2") return MITSUBISHI2;
  if (protocol == "TOSHIBA_AC") return TOSHIBA_AC;
  if (protocol == "DAIKIN" || protocol == "DAIKIN_AC") return DAIKIN;
  if (protocol == "DAIKIN2") return DAIKIN2;
  if (protocol == "GREE") return GREE;
  if (protocol == "COOLIX") return COOLIX;
  if (protocol == "MIDEA") return MIDEA;
  if (protocol == "TCL112AC" || protocol == "TCL") return TCL112AC;
  if (protocol == "HAIER_AC") return HAIER_AC;
  if (protocol == "HITACHI_AC") return HITACHI_AC;
  if (protocol == "WHIRLPOOL_AC") return WHIRLPOOL_AC;
  if (protocol == "SAMSUNG_AC") return SAMSUNG_AC;
  if (protocol == "ELECTRA_AC") return ELECTRA_AC;
  if (protocol == "PANASONIC_AC") return PANASONIC_AC;
  if (protocol == "FUJITSU_AC") return FUJITSU_AC;
  if (protocol == "MITSUBISHI_AC") return MITSUBISHI_AC;
  if (protocol == "CARRIER_AC") return CARRIER_AC;
  if (protocol == "KELON" || protocol == "KELON_AC" || protocol == "KELON AC" ||
      compact == "KELONAC") {
    return KELON;
  }
  if (protocol == "KELON168" || protocol == "KELON168_AC" ||
      protocol == "KELON168 AC" || compact == "KELON168AC") {
    return KELON168;
  }
  if (protocol == "KELVINATOR") return KELVINATOR;
  if (protocol == "VESTEL_AC") return VESTEL_AC;
  if (protocol == "TECO") return TECO;
  if (protocol == "NEOCLIMA") return NEOCLIMA;
  if (protocol == "RC5") return RC5;
  if (protocol == "RC6") return RC6;
  if (protocol == "DISH") return DISH;
  if (protocol == "WHYNTER") return WHYNTER;
  if (protocol == "NIKAI") return NIKAI;
  if (protocol == "MAGIQUEST") return MAGIQUEST;
  if (protocol == "LASERTAG") return LASERTAG;
  if (protocol == "GOODWEATHER") return GOODWEATHER;
  if (protocol == "ARGO") return ARGO;
  return UNKNOWN;
}
}  // namespace

VoiceDemoService *VoiceDemoService::s_instance = nullptr;

/**
 * @brief Constructor - Khởi tạo tất cả các biến thành viên về giá trị mặc định
 * 
 * Thiết lập các con trỏ về nullptr, các cờ trạng thái về false,
 * và khởi tạo cấu trúc InferenceState với các buffer rỗng.
 */
VoiceDemoService::VoiceDemoService()
    : _cmdQueue(nullptr),
      _config(nullptr),
      _recording(false),
      _micI2sRunning(false),
      _captureTaskHandle(nullptr),
      _slicesCollected(0),
      _lastCommandMs(0),
      _voiceLedOn(false),
      _spiffsReady(false),
      _ready(false),
      _wav(nullptr),
      _wavFile(nullptr),
      _audioOut(nullptr) {
  _inference.buffers[0] = nullptr;
  _inference.buffers[1] = nullptr;
  _inference.bufferSelect = 0;
  _inference.bufferReady = 0;
  _inference.bufferCount = 0;
  _inference.sampleCount = 0;
}

/**
 * @brief Kiểm tra dịch vụ nhận diện giọng nói đã sẵn sàng hoạt động chưa
 * @return true nếu dịch vụ đã được khởi tạo thành công và sẵn sàng
 */
bool VoiceDemoService::isReady() const { return _ready; }

/**
 * @brief Khởi tạo dịch vụ nhận diện giọng nói
 * @param cmdQueue Hàng đợi FreeRTOS để gửi lệnh điều khiển khi nhận diện được giọng nói
 * @return true nếu khởi tạo thành công, false nếu thất bại
 * 
 * Quy trình khởi tạo:
 * 1. Cấu hình chân LED báo hiệu giọng nói
 * 2. Mount hệ thống file SPIFFS để phát âm thanh phản hồi
 * 3. Khởi tạo đầu ra âm thanh I2S cho loa
 * 4. Khởi tạo bộ phân loại Edge Impulse
 * 5. Bắt đầu thu âm từ microphone để suy luận
 */
bool VoiceDemoService::begin(QueueHandle_t cmdQueue, ConfigManager *config) {
  if (_ready) {
    return true;
  }

  _cmdQueue = cmdQueue;
  _config = config;
  s_instance = this;

  pinMode(kVoiceLedPin, OUTPUT);
  digitalWrite(kVoiceLedPin, LOW);
  _voiceLedOn = false;

  _spiffsReady = SPIFFS.begin(false);
  if (!_spiffsReady) {
    Serial.println("[VOICE] SPIFFS mount failed. Voice demo disabled.");
    return false;
  }

  _audioOut = new AudioOutputI2S(0, AudioOutputI2S::EXTERNAL_I2S);
  if (!_audioOut) {
    Serial.println("[VOICE] AudioOutputI2S init failed. Voice demo disabled.");
    return false;
  }
  _audioOut->SetPinout(kSpeakerBclkPin, kSpeakerWsPin, kSpeakerDoutPin);
  _audioOut->SetGain(0.2f);

  run_classifier_init();
  if (!microphoneInferenceStart(EI_CLASSIFIER_SLICE_SIZE)) {
    Serial.println("[VOICE] Microphone inference init failed. Voice demo disabled.");
    return false;
  }

  Serial.printf("[VOICE] Heap free: %u, PSRAM free: %u\n", ESP.getFreeHeap(),
                ESP.getFreePsram());
  Serial.println("[VOICE] Voice recognition started.");

  _ready = true;
  return true;
}

/**
 * @brief Vòng lặp xử lý chính - cần được gọi liên tục trong loop() của Arduino
 * 
 * Quy trình xử lý:
 * 1. Xử lý vòng lặp phát âm thanh (nếu đang phát)
 * 2. Nếu đang phát âm thanh thì bỏ qua nhận diện giọng nói
 * 3. Ghi âm và chờ buffer đủ dữ liệu
 * 4. Chạy bộ phân loại liên tục (continuous classifier) trên dữ liệu âm thanh
 * 5. Khi đủ số slice, tìm nhãn có điểm số cao nhất
 * 6. Xử lý kết quả suy luận (bật/tắt thiết bị, phát âm thanh phản hồi)
 */
void VoiceDemoService::loop() {
  if (!_ready) {
    return;
  }

  audioPlaybackLoop();
  if (_wav && _wav->isRunning()) {
    return;
  }

  if (!microphoneInferenceRecord()) {
    return;
  }

  signal_t signal;
  signal.total_length = EI_CLASSIFIER_SLICE_SIZE;
  signal.get_data = &VoiceDemoService::signalGetData;

  ei_impulse_result_t result = {0};
  EI_IMPULSE_ERROR err = run_classifier_continuous(&signal, &result, false);
  if (err != EI_IMPULSE_OK) {
    Serial.printf(
        "[VOICE] run_classifier_continuous failed (%d), heap=%u, psram=%u\n",
        err, ESP.getFreeHeap(), ESP.getFreePsram());
    return;
  }

  if (++_slicesCollected < EI_CLASSIFIER_SLICES_PER_MODEL_WINDOW) {
    return;
  }
  _slicesCollected = 0;

  const char *bestLabel = "unknown";
  float bestScore = 0.0f;
  for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) {
    if (result.classification[i].value > bestScore) {
      bestScore = result.classification[i].value;
      bestLabel = result.classification[i].label;
    }
  }

  Serial.printf("[VOICE] label=%s score=%.2f\n", bestLabel, bestScore);
  processInferenceResult(bestLabel, bestScore);
}

/**
 * @brief Task FreeRTOS thu thập mẫu âm thanh từ microphone
 * @param param Con trỏ đến instance VoiceDemoService
 * 
 * Đây là wrapper static để có thể sử dụng làm hàm task cho xTaskCreate.
 * Gọi hàm captureSamplesLoop() của instance và tự xóa task khi hoàn thành.
 */
void VoiceDemoService::captureSamplesTask(void *param) {
  auto *self = static_cast<VoiceDemoService *>(param);
  if (self) {
    self->captureSamplesLoop();
  }
  vTaskDelete(nullptr);
}

/**
 * @brief Vòng lặp thu thập mẫu âm thanh liên tục từ I2S microphone
 * 
 * Chạy trong task riêng biệt, liên tục:
 * 1. Đọc dữ liệu từ I2S DMA buffer vào _sampleBuffer
 * 2. Khuếch đại tín hiệu x8 để tăng độ nhạy
 * 3. Gọi callback để lưu vào buffer suy luận
 * 
 * Vòng lặp dừng khi _recording = false
 */
void VoiceDemoService::captureSamplesLoop() {
  while (_recording) {
    size_t bytesRead = 0;
    esp_err_t err =
        i2s_read(kMicI2sPort, _sampleBuffer, kDmaReadSize, &bytesRead, 100);
    if (err != ESP_OK || bytesRead == 0) {
      continue;
    }

    const uint32_t sampleCount = bytesRead >> 1;
    for (uint32_t i = 0; i < sampleCount; i++) {
      _sampleBuffer[i] = static_cast<int16_t>(_sampleBuffer[i] * kMicGain);
    }

    audioInferenceCallback(static_cast<uint32_t>(bytesRead));
  }

  _captureTaskHandle = nullptr;
}

/**
 * @brief Callback xử lý dữ liệu âm thanh vừa thu được
 * @param nBytes Số byte dữ liệu trong _sampleBuffer
 * 
 * Sao chép mẫu từ _sampleBuffer vào buffer suy luận đang active.
 * Sử dụng kỹ thuật double buffering:
 * - Khi buffer đầy, chuyển sang buffer còn lại (bufferSelect ^= 1)
 * - Đặt cờ bufferReady = 1 để báo hiệu có dữ liệu sẵn sàng xử lý
 */
void VoiceDemoService::audioInferenceCallback(uint32_t nBytes) {
  const uint32_t sampleCount = nBytes >> 1;
  for (uint32_t i = 0; i < sampleCount; i++) {
    _inference.buffers[_inference.bufferSelect][_inference.bufferCount++] =
        _sampleBuffer[i];
    if (_inference.bufferCount >= _inference.sampleCount) {
      _inference.bufferSelect ^= 1;
      _inference.bufferCount = 0;
      _inference.bufferReady = 1;
    }
  }
}

/**
 * @brief Khởi tạo giao tiếp I2S cho microphone
 * @param sampleRate Tần số lấy mẫu (Hz), thường là 16000Hz cho nhận diện giọng nói
 * @return 0 nếu thành công, -1 nếu thất bại
 * 
 * Cấu hình I2S:
 * - Chế độ Master RX (nhận dữ liệu từ microphone)
 * - 16-bit mỗi mẫu, chỉ kênh trái
 * - 8 DMA buffer, mỗi buffer 512 byte
 */
int VoiceDemoService::micI2sInit(uint32_t sampleRate) {
  i2s_config_t config = {
      .mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_RX |
                                      I2S_MODE_TX),
      .sample_rate = sampleRate,
      .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
      .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT,
      .communication_format = I2S_COMM_FORMAT_I2S,
      .intr_alloc_flags = 0,
      .dma_buf_count = 8,
      .dma_buf_len = 512,
      .use_apll = false,
      .tx_desc_auto_clear = false,
      .fixed_mclk = -1};

  i2s_pin_config_t pins = {
      .bck_io_num = kMicBclkPin,
      .ws_io_num = kMicWsPin,
      .data_out_num = -1,
      .data_in_num = kMicDinPin};

  if (i2s_driver_install(kMicI2sPort, &config, 0, nullptr) != ESP_OK) {
    return -1;
  }
  if (i2s_set_pin(kMicI2sPort, &pins) != ESP_OK) {
    i2s_driver_uninstall(kMicI2sPort);
    return -1;
  }
  if (i2s_zero_dma_buffer(kMicI2sPort) != ESP_OK) {
    i2s_driver_uninstall(kMicI2sPort);
    return -1;
  }

  _micI2sRunning = true;
  return 0;
}

/**
 * @brief Hủy khởi tạo I2S microphone và giải phóng tài nguyên driver
 * 
 * Gỡ cài đặt driver I2S và cập nhật cờ _micI2sRunning.
 * An toàn để gọi nhiều lần - kiểm tra trạng thái trước khi thực hiện.
 */
void VoiceDemoService::micI2sDeinit() {
  if (!_micI2sRunning) {
    return;
  }
  i2s_driver_uninstall(kMicI2sPort);
  _micI2sRunning = false;
}

/**
 * @brief Bắt đầu quá trình thu âm cho suy luận Edge Impulse
 * @param sampleCount Số lượng mẫu cần thu cho mỗi slice (EI_CLASSIFIER_SLICE_SIZE)
 * @return true nếu khởi tạo thành công
 * 
 * Quy trình:
 * 1. Cấp phát 2 buffer cho double buffering
 * 2. Khởi tạo I2S microphone với tần số của model
 * 3. Tạo task FreeRTOS để thu mẫu liên tục
 */
bool VoiceDemoService::microphoneInferenceStart(uint32_t sampleCount) {
  _inference.buffers[0] =
      static_cast<int16_t *>(malloc(sampleCount * sizeof(int16_t)));
  _inference.buffers[1] =
      static_cast<int16_t *>(malloc(sampleCount * sizeof(int16_t)));
  if (!_inference.buffers[0] || !_inference.buffers[1]) {
    cleanupInferenceBuffers();
    return false;
  }

  _inference.bufferSelect = 0;
  _inference.bufferReady = 0;
  _inference.bufferCount = 0;
  _inference.sampleCount = sampleCount;

  if (micI2sInit(EI_CLASSIFIER_FREQUENCY) != 0) {
    cleanupInferenceBuffers();
    return false;
  }

  _recording = true;
  if (xTaskCreate(VoiceDemoService::captureSamplesTask, "VoiceCapture", 1024 * 8,
                  this, 10, &_captureTaskHandle) != pdPASS) {
    _recording = false;
    micI2sDeinit();
    cleanupInferenceBuffers();
    return false;
  }
  return true;
}

/**
 * @brief Chờ và ghi nhận khi có đủ dữ liệu âm thanh cho một slice suy luận
 * @return true khi buffer đã sẵn sàng với đủ dữ liệu
 * 
 * Hàm blocking - chờ cho đến khi cờ bufferReady được đặt bởi
 * audioInferenceCallback(). Sau đó reset cờ để chuẩn bị cho lần sau.
 */
bool VoiceDemoService::microphoneInferenceRecord() {
  while (_inference.bufferReady == 0) {
    delay(1);
  }
  _inference.bufferReady = 0;
  return true;
}

/**
 * @brief Tạm dừng thu âm từ microphone
 * 
 * Dừng task thu mẫu và giải phóng driver I2S.
 * Cần thiết khi phát âm thanh qua loa để tránh xung đột
 * và tiết kiệm tài nguyên CPU.
 * Delay 120ms để đảm bảo i2s_read (timeout 100ms) hoàn thành.
 */
void VoiceDemoService::microphoneCapturePause() {
  if (!_recording) {
    return;
  }
  _recording = false;
  delay(120);  // i2s_read timeout is 100ms.
  micI2sDeinit();
  Serial.println("[VOICE] microphone paused");
}

/**
 * @brief Tiếp tục thu âm sau khi tạm dừng
 * @return true nếu tiếp tục thành công
 * 
 * Khởi tạo lại I2S và tạo task thu mẫu mới.
 * Reset các bộ đếm buffer để bắt đầu từ đầu.
 * Kiểm tra nếu đã đang chạy thì trả về true ngay.
 */
bool VoiceDemoService::microphoneCaptureResume() {
  if (_recording && _micI2sRunning) {
    return true;
  }
  if (micI2sInit(EI_CLASSIFIER_FREQUENCY) != 0) {
    return false;
  }
  _inference.bufferCount = 0;
  _inference.bufferReady = 0;
  _recording = true;
  if (xTaskCreate(VoiceDemoService::captureSamplesTask, "VoiceCapture", 1024 * 8,
                  this, 10, &_captureTaskHandle) != pdPASS) {
    _recording = false;
    micI2sDeinit();
    return false;
  }

  Serial.println("[VOICE] microphone resumed");
  return true;
}

/**
 * @brief Giải phóng bộ nhớ của các buffer suy luận
 * 
 * Free cả 2 buffer trong cấu trúc InferenceState và đặt về nullptr.
 * An toàn để gọi nhiều lần - kiểm tra nullptr trước khi free.
 */
void VoiceDemoService::cleanupInferenceBuffers() {
  if (_inference.buffers[0]) {
    free(_inference.buffers[0]);
    _inference.buffers[0] = nullptr;
  }
  if (_inference.buffers[1]) {
    free(_inference.buffers[1]);
    _inference.buffers[1] = nullptr;
  }
}

/**
 * @brief Callback static để Edge Impulse lấy dữ liệu tín hiệu
 * @param offset Vị trí bắt đầu trong buffer
 * @param length Số lượng mẫu cần lấy
 * @param outPtr Con trỏ đến mảng float để ghi dữ liệu ra
 * @return 0 nếu thành công, -1 nếu instance không tồn tại
 * 
 * Wrapper static cần thiết vì Edge Impulse yêu cầu function pointer.
 * Chuyển tiếp đến signalGetDataImpl() của singleton instance.
 */
int VoiceDemoService::signalGetData(size_t offset, size_t length, float *outPtr) {
  if (!s_instance) {
    return -1;
  }
  return s_instance->signalGetDataImpl(offset, length, outPtr);
}

/**
 * @brief Triển khai lấy dữ liệu tín hiệu cho Edge Impulse classifier
 * @param offset Vị trí bắt đầu trong buffer
 * @param length Số lượng mẫu cần lấy
 * @param outPtr Con trỏ đến mảng float để ghi dữ liệu
 * @return 0 (luôn thành công)
 * 
 * Chuyển đổi dữ liệu int16 từ buffer không active (đã đầy)
 * sang float để Edge Impulse xử lý. Sử dụng XOR để lấy buffer đối diện.
 */
int VoiceDemoService::signalGetDataImpl(size_t offset, size_t length,
                                        float *outPtr) {
  numpy::int16_to_float(&_inference.buffers[_inference.bufferSelect ^ 1][offset],
                        outPtr, length);
  return 0;
}

/**
 * @brief Dừng phát âm thanh và giải phóng tài nguyên
 * 
 * Dừng và xóa các đối tượng AudioGeneratorWAV và AudioFileSourceSPIFFS.
 * Cần gọi trước khi phát file mới hoặc khi kết thúc phát âm thanh.
 */
void VoiceDemoService::stopAudioPlayback() {
  if (_wav) {
    _wav->stop();
    delete _wav;
    _wav = nullptr;
  }
  if (_wavFile) {
    delete _wavFile;
    _wavFile = nullptr;
  }
}

/**
 * @brief Vòng lặp xử lý phát âm thanh - cần gọi liên tục khi đang phát
 * 
 * Nếu đang có file WAV đang phát:
 * - Gọi loop() của AudioGeneratorWAV để tiếp tục giải mã và phát
 * - Khi phát xong, dọn dẹp và tiếp tục thu âm từ microphone
 */
void VoiceDemoService::audioPlaybackLoop() {
  if (!_wav) {
    return;
  }
  if (_wav->isRunning() && _wav->loop()) {
    return;
  }

  stopAudioPlayback();
  if (!microphoneCaptureResume()) {
    Serial.println("[VOICE] failed to resume microphone I2S.");
  }
}

/**
 * @brief Phát file âm thanh WAV từ SPIFFS
 * @param path Đường dẫn file trong SPIFFS (ví dụ: "/bat.wav")
 * @return true nếu bắt đầu phát thành công
 * 
 * Quy trình:
 * 1. Kiểm tra file tồn tại trong SPIFFS
 * 2. Tạm dừng microphone (tránh xung đột I2S)
 * 3. Dừng phát âm thanh hiện tại (nếu có)
 * 4. Tạo AudioFileSourceSPIFFS và AudioGeneratorWAV mới
 * 5. Bắt đầu phát âm thanh qua I2S
 */
bool VoiceDemoService::playWav(const char *path) {
  if (!_audioOut || !_spiffsReady) {
    return false;
  }
  if (!SPIFFS.exists(path)) {
    Serial.printf("[VOICE] missing audio file: %s\n", path);
    Serial.println("[VOICE] upload SPIFFS: pio run -t uploadfs");
    return false;
  }

  microphoneCapturePause();
  stopAudioPlayback();

  _wavFile = new AudioFileSourceSPIFFS(path);
  _wav = new AudioGeneratorWAV();
  if (!_wavFile || !_wav) {
    stopAudioPlayback();
    microphoneCaptureResume();
    return false;
  }
  if (!_wav->begin(_wavFile, _audioOut)) {
    stopAudioPlayback();
    microphoneCaptureResume();
    Serial.printf("[VOICE] cannot play WAV: %s\n", path);
    return false;
  }

  Serial.printf("[VOICE] play: %s\n", path);
  return true;
}

/**
 * @brief Đưa lệnh bật/tắt demo vào hàng đợi để xử lý
 * @param label Nhãn lệnh được nhận diện ("bat dieu hoa"/"tat dieu hoa")
 * @param score Điểm số độ tin cậy của nhận diện
 * @return true nếu gửi vào hàng đợi thành công
 * 
 * Tạo cấu trúc CommandMsg với commandKey="demo.power" và gửi vào
 * hàng đợi FreeRTOS. Lệnh sẽ được xử lý bởi IrService để gửi tín hiệu IR.
 */
bool VoiceDemoService::enqueueMappedVoiceCommand(bool isVoiceOn,
                                                 const char *label,
                                                 float score) {
  if (!_cmdQueue) {
    Serial.println("[VOICE] command queue unavailable");
    return false;
  }
  if (!_config) {
    Serial.println("[VOICE] config manager unavailable");
    return false;
  }

  String mappedCommandKey;
  String payloadJson;
  if (!_config->loadVoiceCommandPayload(isVoiceOn, mappedCommandKey,
                                        payloadJson)) {
    Serial.printf("[VOICE] voice mapping missing for %s\n",
                  isVoiceOn ? "voice_on" : "voice_off");
    return false;
  }

  DynamicJsonDocument payloadDoc(8192);
  DeserializationError jsonErr = deserializeJson(payloadDoc, payloadJson);
  if (jsonErr) {
    Serial.printf("[VOICE] invalid voice payload key=%s\n",
                  mappedCommandKey.c_str());
    return false;
  }

  CommandMsg cmd = {};
  snprintf(cmd.requestId, sizeof(cmd.requestId), "voice-%lu",
           static_cast<unsigned long>(millis()));
  strncpy(cmd.commandKey, mappedCommandKey.c_str(), sizeof(cmd.commandKey) - 1);
  cmd.commandKey[sizeof(cmd.commandKey) - 1] = '\0';
  cmd.ts = static_cast<uint32_t>(millis() / 1000);
  cmd.hasProtocol = false;
  cmd.type = UNKNOWN;
  cmd.value = 0;
  cmd.nbits = 0;
  cmd.address = 0;
  cmd.command = 0;
  cmd.hasAcState = false;
  cmd.hasPower = false;
  cmd.powerOn = true;
  cmd.hasModeValue = false;
  cmd.modeValue = 0;
  cmd.hasFanValue = false;
  cmd.fanValue = 0;
  cmd.hasButtonCode = false;
  cmd.buttonCode = 0;
  cmd.hasCmdCode = false;
  cmd.cmdCode = 0;
  cmd.hasDisplayTemp = false;
  cmd.displayTemp = 0;
  cmd.hasHumidity = false;
  cmd.humidity = 0;
  cmd.hasFanSpecial = false;
  cmd.fanSpecial = 0;
  cmd.hasPowerSpecial = false;
  cmd.powerSpecial = 0;
  cmd.hasSpecial = false;
  cmd.special = 0;
  cmd.hasSleepBool = false;
  cmd.sleepOn = false;
  cmd.tempC = 0;
  cmd.mode[0] = '\0';
  cmd.fan[0] = '\0';
  cmd.swingV[0] = '\0';
  cmd.swingH[0] = '\0';
  cmd.quiet = false;
  cmd.turbo = false;
  cmd.econo = false;
  cmd.light = false;
  cmd.filter = false;
  cmd.clean = false;
  cmd.sleepMinutes = -1;
  uint16_t repeat = 0;
  if (!payloadDoc["repeat"].isNull()) {
    repeat = payloadDoc["repeat"].as<uint16_t>();
  } else if (!payloadDoc["repeats"].isNull()) {
    repeat = payloadDoc["repeats"].as<uint16_t>();
  }
  cmd.repeat = clampVoiceRepeat(repeat);
  cmd.freqKhz = clampVoiceFreqKhz(payloadDoc["freq_khz"] | 38);
  cmd.isRaw = false;
  cmd.rawData = nullptr;

  const JsonArray rawArr = payloadDoc["raw_data"].as<JsonArray>();
  if (!rawArr.isNull() && rawArr.size() > 0) {
    cmd.isRaw = true;
    cmd.rawData = new std::vector<uint16_t>();
    cmd.rawData->reserve(rawArr.size());
    for (JsonVariant v : rawArr) {
      cmd.rawData->push_back(v.as<uint16_t>());
    }
    if (cmd.rawData->empty()) {
      delete cmd.rawData;
      cmd.rawData = nullptr;
      Serial.printf("[VOICE] raw payload empty key=%s\n", mappedCommandKey.c_str());
      return false;
    }
  } else {
    const char *protoStr = payloadDoc["protocol"] | "";
    if (strlen(protoStr) == 0) {
      Serial.printf("[VOICE] missing raw_data/protocol key=%s\n",
                    mappedCommandKey.c_str());
      return false;
    }
    cmd.type = voiceProtocolToType(String(protoStr));
    if (cmd.type == UNKNOWN) {
      Serial.printf("[VOICE] unsupported protocol=%s key=%s\n", protoStr,
                    mappedCommandKey.c_str());
      return false;
    }

    uint64_t parsedValue = 0;
    if (parseVoiceUint64Like(payloadDoc["value"], &parsedValue)) {
      cmd.value = parsedValue;
    }

    int32_t numericField = 0;
    if (parseVoiceIntLike(payloadDoc["nbits"], &numericField) ||
        parseVoiceIntLike(payloadDoc["bits"], &numericField)) {
      cmd.nbits = static_cast<uint16_t>(numericField);
    }
    if (parseVoiceIntLike(payloadDoc["address"], &numericField)) {
      cmd.address = static_cast<uint16_t>(numericField);
    }
    if (parseVoiceIntLike(payloadDoc["command"], &numericField)) {
      cmd.command = static_cast<uint16_t>(numericField);
    }

    const char *modeStr = readVoiceStringField(payloadDoc, "mode");
    const char *fanStr = readVoiceStringField(payloadDoc, "fan");
    const char *swingVStr = readVoiceStringField(payloadDoc, "swing_v", "swingV");
    const char *swingHStr = readVoiceStringField(payloadDoc, "swing_h", "swingH");
    if (strlen(modeStr) > 0) {
      strncpy(cmd.mode, modeStr, sizeof(cmd.mode) - 1);
      cmd.mode[sizeof(cmd.mode) - 1] = '\0';
      cmd.hasAcState = true;
    }
    if (strlen(fanStr) > 0) {
      strncpy(cmd.fan, fanStr, sizeof(cmd.fan) - 1);
      cmd.fan[sizeof(cmd.fan) - 1] = '\0';
      cmd.hasAcState = true;
    }
    if (strlen(swingVStr) > 0) {
      strncpy(cmd.swingV, swingVStr, sizeof(cmd.swingV) - 1);
      cmd.swingV[sizeof(cmd.swingV) - 1] = '\0';
      cmd.hasAcState = true;
    }
    if (strlen(swingHStr) > 0) {
      strncpy(cmd.swingH, swingHStr, sizeof(cmd.swingH) - 1);
      cmd.swingH[sizeof(cmd.swingH) - 1] = '\0';
      cmd.hasAcState = true;
    }

    if (parseVoiceIntLike(payloadDoc["mode_value"], &numericField)) {
      cmd.hasModeValue = true;
      cmd.modeValue = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["fan_value"], &numericField)) {
      cmd.hasFanValue = true;
      cmd.fanValue = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["button_code"], &numericField)) {
      cmd.hasButtonCode = true;
      cmd.buttonCode = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["cmd_code"], &numericField)) {
      cmd.hasCmdCode = true;
      cmd.cmdCode = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["display_temp"], &numericField)) {
      cmd.hasDisplayTemp = true;
      cmd.displayTemp = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["humidity"], &numericField)) {
      cmd.hasHumidity = true;
      cmd.humidity = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["fan_special"], &numericField)) {
      cmd.hasFanSpecial = true;
      cmd.fanSpecial = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["power_special"], &numericField)) {
      cmd.hasPowerSpecial = true;
      cmd.powerSpecial = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }
    if (parseVoiceIntLike(payloadDoc["special"], &numericField)) {
      cmd.hasSpecial = true;
      cmd.special = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }

    if (!payloadDoc["power"].isNull()) {
      cmd.hasPower = true;
      cmd.powerOn = parseVoiceBoolLike(payloadDoc["power"], true);
      cmd.hasAcState = true;
    }
    if (!payloadDoc["quiet"].isNull()) {
      cmd.quiet = parseVoiceBoolLike(payloadDoc["quiet"], false);
      cmd.hasAcState = true;
    }
    if (!payloadDoc["turbo"].isNull() || !payloadDoc["powerful"].isNull()) {
      cmd.turbo = parseVoiceBoolLike(payloadDoc["turbo"], false) ||
                  parseVoiceBoolLike(payloadDoc["powerful"], false);
      cmd.hasAcState = true;
    }
    if (!payloadDoc["econo"].isNull() || !payloadDoc["eco"].isNull()) {
      cmd.econo = parseVoiceBoolLike(payloadDoc["econo"], false) ||
                  parseVoiceBoolLike(payloadDoc["eco"], false);
      cmd.hasAcState = true;
    }
    if (!payloadDoc["light"].isNull()) {
      cmd.light = parseVoiceBoolLike(payloadDoc["light"], false);
      cmd.hasAcState = true;
    }
    if (!payloadDoc["filter"].isNull() || !payloadDoc["health"].isNull()) {
      cmd.filter = parseVoiceBoolLike(payloadDoc["filter"], false) ||
                   parseVoiceBoolLike(payloadDoc["health"], false);
      cmd.hasAcState = true;
    }
    if (!payloadDoc["clean"].isNull()) {
      cmd.clean = parseVoiceBoolLike(payloadDoc["clean"], false);
      cmd.hasAcState = true;
    }

    bool hasSleepMinutes = false;
    if (parseVoiceIntLike(payloadDoc["sleep_minutes"], &numericField)) {
      cmd.sleepMinutes = clampVoiceInt16(numericField);
      hasSleepMinutes = true;
      cmd.hasAcState = true;
    }
    if (!payloadDoc["sleep"].isNull()) {
      bool sleepBool = false;
      if (parseVoiceBoolToken(payloadDoc["sleep"], &sleepBool)) {
        cmd.hasSleepBool = true;
        cmd.sleepOn = sleepBool;
        cmd.hasAcState = true;
        if (!sleepBool) {
          cmd.sleepMinutes = -1;
        } else if (!hasSleepMinutes && cmd.sleepMinutes < 0) {
          cmd.sleepMinutes = 0;
        }
      } else if (parseVoiceIntLike(payloadDoc["sleep"], &numericField)) {
        cmd.sleepMinutes = clampVoiceInt16(numericField);
        hasSleepMinutes = true;
        cmd.hasAcState = true;
      }
    }

    if (parseVoiceIntLike(payloadDoc["temp"], &numericField)) {
      cmd.tempC = clampVoiceInt16(numericField);
      cmd.hasAcState = true;
    }

    if (!cmd.hasAcState && cmd.value == 0 && cmd.address == 0 && cmd.command == 0) {
      Serial.printf("[VOICE] protocol payload missing data key=%s\n",
                    mappedCommandKey.c_str());
      return false;
    }

    cmd.hasProtocol = true;
    cmd.isRaw = false;
  }

  if (xQueueSend(_cmdQueue, &cmd, 0) != pdTRUE) {
    if (cmd.rawData) {
      delete cmd.rawData;
      cmd.rawData = nullptr;
    }
    Serial.printf("[VOICE] enqueue failed (queue full) label=%s score=%.2f\n",
                  label, score);
    return false;
  }

  if (cmd.isRaw && cmd.rawData) {
    Serial.printf(
        "[VOICE] enqueue voice map label=%s key=%s mode=raw raw_len=%u score=%.2f\n",
        label, cmd.commandKey,
        static_cast<unsigned int>(cmd.rawData->size()), score);
  } else {
    Serial.printf(
        "[VOICE] enqueue voice map label=%s key=%s mode=protocol protocol=%d score=%.2f\n",
        label, cmd.commandKey, static_cast<int>(cmd.type), score);
  }
  return true;
}

/**
 * @brief Xử lý kết quả suy luận từ Edge Impulse classifier
 * @param label Nhãn có điểm số cao nhất
 * @param score Điểm số độ tin cậy (0.0 - 1.0)
 * 
 * Kiểm tra ngưỡng và cooldown, sau đó thực hiện hành động tương ứng:
 * - "hey_milk_milk": Phát âm thanh xác nhận đang nghe
 * - "bat dieu hoa": Bật LED, gửi lệnh IR, phát âm thanh "bật"
 * - "tat dieu hoa": Tắt LED, gửi lệnh IR, phát âm thanh "tắt"
 * 
 * Cập nhật _lastCommandMs để tránh nhận lệnh liên tục (debounce).
 */
void VoiceDemoService::processInferenceResult(const char *label, float score) {
  if (score < kCommandThreshold) {
    return;
  }
  if (millis() - _lastCommandMs < kCommandCooldownMs) {
    return;
  }

  bool actionTaken = false;

  if (strcmp(label, "hey_milk_milk") == 0) {
    actionTaken = playWav("/nghe.wav");
  } else if (strcmp(label, "bat dieu hoa") == 0) {
    if (!_voiceLedOn) {
      digitalWrite(kVoiceLedPin, HIGH);
      _voiceLedOn = true;
      Serial.println("[VOICE] LED ON");
    }
    const bool sent = enqueueMappedVoiceCommand(true, label, score);
    const bool played = playWav("/bat.wav");
    actionTaken = sent || played;
  } else if (strcmp(label, "tat dieu hoa") == 0) {
    if (_voiceLedOn) {
      digitalWrite(kVoiceLedPin, LOW);
      _voiceLedOn = false;
      Serial.println("[VOICE] LED OFF");
    }
    const bool sent = enqueueMappedVoiceCommand(false, label, score);
    const bool played = playWav("/tat.wav");
    actionTaken = sent || played;
  }

  if (actionTaken) {
    _lastCommandMs = millis();
  }
}

#if !defined(EI_CLASSIFIER_SENSOR) || \
    EI_CLASSIFIER_SENSOR != EI_CLASSIFIER_SENSOR_MICROPHONE
#error "Model is not a microphone model."
#endif
