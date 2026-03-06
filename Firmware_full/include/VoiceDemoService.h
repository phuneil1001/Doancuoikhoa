#ifndef VOICE_DEMO_SERVICE_H
#define VOICE_DEMO_SERVICE_H

#include <Arduino.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

class AudioFileSourceSPIFFS;
class AudioGeneratorWAV;
class AudioOutputI2S;
class ConfigManager;

class VoiceDemoService {
public:
  VoiceDemoService();

  bool begin(QueueHandle_t cmdQueue, ConfigManager *config);  // Khởi tạo dịch vụ nhận diện giọng nói
  void loop();                          // Vòng lặp xử lý chính
  bool isReady() const;                 // Kiểm tra dịch vụ đã sẵn sàng chưa

private:
  // Cấu trúc lưu trạng thái suy luận âm thanh
  struct InferenceState {
    int16_t *buffers[2];              // Mảng 2 buffer để lưu mẫu âm thanh (double buffering)
    uint8_t bufferSelect;             // Chỉ số buffer đang được chọn (0 hoặc 1)
    volatile uint8_t bufferReady;     // Cờ báo buffer đã sẵn sàng để xử lý
    uint32_t bufferCount;             // Số lượng buffer đã thu thập
    uint32_t sampleCount;             // Tổng số mẫu âm thanh cần thu
  };

  // Hằng số cấu hình nhận diện giọng nói
  static constexpr float kCommandThreshold = 0.55f;      // Ngưỡng độ tin cậy để nhận diện lệnh (50%)
  static constexpr uint32_t kCommandCooldownMs = 1500;  // Thời gian chờ giữa các lệnh (ms)
  static constexpr uint32_t kDmaReadSize = 2048;        // Kích thước đọc DMA mỗi lần
  static constexpr float kMicGain = 10.0f;              // He so khuyech dai mau mic (tang = nhay hon)

  // Chân kết nối microphone I2S
  static constexpr int kMicBclkPin = 17;    // Chân xung clock bit cho microphone
  static constexpr int kMicWsPin = 18;      // Chân chọn word (Left/Right) cho microphone
  static constexpr int kMicDinPin = 8;      // Chân dữ liệu vào từ microphone

  // Chân kết nối loa I2S
  static constexpr int kSpeakerBclkPin = 47;  // Chân xung clock bit cho loa
  static constexpr int kSpeakerWsPin = 48;    // Chân chọn word (Left/Right) cho loa
  static constexpr int kSpeakerDoutPin = 21;  // Chân dữ liệu ra đến loa

  static constexpr int kVoiceLedPin = 5;      // Chân điều khiển LED báo hiệu giọng nói

  static VoiceDemoService *s_instance;        // Con trỏ instance tĩnh (singleton pattern)

  // Các hàm static cho task FreeRTOS và callback
  static void captureSamplesTask(void *param);                          // Task thu thập mẫu âm thanh
  static int signalGetData(size_t offset, size_t length, float *outPtr); // Callback lấy dữ liệu tín hiệu

  // Các hàm xử lý nội bộ
  int signalGetDataImpl(size_t offset, size_t length, float *outPtr);   // Triển khai lấy dữ liệu tín hiệu
  void captureSamplesLoop();                                             // Vòng lặp thu thập mẫu
  void audioInferenceCallback(uint32_t nBytes);                          // Callback khi có dữ liệu suy luận
  int micI2sInit(uint32_t sampleRate);                                   // Khởi tạo I2S cho microphone
  void micI2sDeinit();                                                   // Hủy khởi tạo I2S microphone
  bool microphoneInferenceStart(uint32_t sampleCount);                   // Bắt đầu thu âm để suy luận
  bool microphoneInferenceRecord();                                      // Ghi âm cho suy luận
  void microphoneCapturePause();                                         // Tạm dừng thu âm
  bool microphoneCaptureResume();                                        // Tiếp tục thu âm
  void cleanupInferenceBuffers();                                        // Dọn dẹp buffer suy luận
  void stopAudioPlayback();                                              // Dừng phát âm thanh
  void audioPlaybackLoop();                                              // Vòng lặp phát âm thanh
  bool playWav(const char *path);                                        // Phát file WAV từ đường dẫn
  bool enqueueMappedVoiceCommand(bool isVoiceOn, const char *label, float score);  // Đưa lệnh map trong flash vào hàng đợi
  void processInferenceResult(const char *label, float score);           // Xử lý kết quả suy luận

  // Biến thành viên
  QueueHandle_t _cmdQueue;                    // Hàng đợi lệnh điều khiển
  ConfigManager *_config;                     // Quản lý cấu hình/NVS cho voice map
  InferenceState _inference;                  // Trạng thái suy luận hiện tại
  int16_t _sampleBuffer[kDmaReadSize];        // Buffer tạm lưu mẫu âm thanh từ DMA
  volatile bool _recording;                   // Cờ đang ghi âm (volatile vì dùng đa luồng)
  bool _micI2sRunning;                        // Trạng thái I2S microphone đang chạy
  TaskHandle_t _captureTaskHandle;            // Handle của task thu thập mẫu
  int _slicesCollected;                       // Số lượng slice đã thu thập
  uint32_t _lastCommandMs;                    // Thời điểm lệnh cuối cùng được nhận (ms)
  bool _voiceLedOn;                           // Trạng thái LED báo giọng nói
  bool _spiffsReady;                          // Cờ SPIFFS đã sẵn sàng
  bool _ready;                                // Cờ dịch vụ đã sẵn sàng hoạt động

  // Các đối tượng phát âm thanh
  AudioGeneratorWAV *_wav;                    // Bộ giải mã file WAV
  AudioFileSourceSPIFFS *_wavFile;            // Nguồn file WAV từ SPIFFS
  AudioOutputI2S *_audioOut;                  // Đầu ra âm thanh qua I2S
};

#endif
