class Command {
  final String deviceId;
  final String commandKey;
  final String name;
  final String? protocol;
  final int? freq;
  final int? repeat;
  final DateTime? learnedAt;
  final String? rawData;

  const Command({
    required this.deviceId,
    required this.commandKey,
    required this.name,
    required this.protocol,
    required this.freq,
    required this.repeat,
    required this.learnedAt,
    required this.rawData,
  });

  factory Command.fromJson(Map<String, dynamic> json, {String? keyOverride}) {
    String readString(List<String> keys, {String fallback = ''}) {
      for (final key in keys) {
        final value = json[key];
        if (value != null && value.toString().isNotEmpty) {
          return value.toString();
        }
      }
      return fallback;
    }

    int? readInt(List<String> keys) {
      for (final key in keys) {
        final value = json[key];
        if (value == null) continue;
        if (value is int) return value;
        if (value is double) return value.toInt();
        return int.tryParse(value.toString());
      }
      return null;
    }

    DateTime? parseDate(dynamic value) {
      if (value == null) return null;
      if (value is int) {
        if (value > 1000000000000) {
          return DateTime.fromMillisecondsSinceEpoch(value, isUtc: true).toLocal();
        }
        return DateTime.fromMillisecondsSinceEpoch(value * 1000, isUtc: true).toLocal();
      }
      if (value is String) {
        return DateTime.tryParse(value)?.toLocal();
      }
      return null;
    }

    final protocolValue = readString(['protocol'], fallback: '');
    final rawValue = readString(['raw_data', 'rawData'], fallback: '');
    return Command(
      deviceId: readString(['device_id', 'deviceId']),
      commandKey: keyOverride ?? readString(['commandKey', 'command_key', 'key']),
      name: readString(['name'], fallback: keyOverride ?? 'Command'),
      protocol: protocolValue.isEmpty ? null : protocolValue,
      freq: readInt(['freq', 'frequency']),
      repeat: readInt(['repeat']),
      learnedAt: parseDate(json['learned_at'] ?? json['learnedAt']),
      rawData: rawValue.isEmpty ? null : rawValue,
    );
  }

  bool get isLearned => rawData != null && rawData!.isNotEmpty;
}
