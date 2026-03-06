/// Model cho thong tin firmware OTA
class FirmwareInfo {
  final String filename;
  final String version;
  final int size;
  final String md5;
  final double modified;

  const FirmwareInfo({
    required this.filename,
    required this.version,
    required this.size,
    required this.md5,
    required this.modified,
  });

  factory FirmwareInfo.fromJson(Map<String, dynamic> json) {
    // Trich xuat version tu filename (firmware_v1.0.1.bin -> 1.0.1)
    final filename = json['filename']?.toString() ?? '';
    var version = 'unknown';
    final match = RegExp(r'firmware_v(.+)\.bin').firstMatch(filename);
    if (match != null) {
      version = match.group(1) ?? 'unknown';
    }

    int parseInt(dynamic value) {
      if (value is int) return value;
      if (value is num) return value.toInt();
      return int.tryParse(value.toString()) ?? 0;
    }

    double parseDouble(dynamic value) {
      if (value is double) return value;
      if (value is num) return value.toDouble();
      return double.tryParse(value.toString()) ?? 0;
    }

    return FirmwareInfo(
      filename: filename,
      version: version,
      size: parseInt(json['size']),
      md5: json['md5']?.toString() ?? '',
      modified: parseDouble(json['modified']),
    );
  }

  /// Format file size hien thi
  String get formattedSize {
    if (size < 1024) return '$size B';
    if (size < 1024 * 1024) return '${(size / 1024).toStringAsFixed(1)} KB';
    return '${(size / (1024 * 1024)).toStringAsFixed(2)} MB';
  }

  /// Format thoi gian modified
  String get formattedDate {
    final date = DateTime.fromMillisecondsSinceEpoch((modified * 1000).toInt());
    return '${date.day}/${date.month}/${date.year} ${date.hour}:${date.minute.toString().padLeft(2, '0')}';
  }
}

/// Ket qua trigger OTA
class OtaTriggerResult {
  final bool success;
  final String requestId;
  final String deviceId;
  final String firmwareUrl;
  final String md5;
  final String? error;

  const OtaTriggerResult({
    required this.success,
    required this.requestId,
    required this.deviceId,
    required this.firmwareUrl,
    required this.md5,
    this.error,
  });

  factory OtaTriggerResult.fromJson(Map<String, dynamic> json) {
    return OtaTriggerResult(
      success: json['success'] == true,
      requestId: json['request_id']?.toString() ?? '',
      deviceId: json['device_id']?.toString() ?? '',
      firmwareUrl: json['firmware_url']?.toString() ?? '',
      md5: json['md5']?.toString() ?? '',
      error: json['error']?.toString(),
    );
  }

  factory OtaTriggerResult.error(String message) {
    return OtaTriggerResult(
      success: false,
      requestId: '',
      deviceId: '',
      firmwareUrl: '',
      md5: '',
      error: message,
    );
  }
}

