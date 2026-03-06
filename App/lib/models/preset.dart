import 'device.dart';

class Preset {
  final String presetId;
  final String name;
  final DeviceType type;
  final String? brand;
  final String? model;
  final String? layoutVersion;
  final Map<String, String> commands;
  final String? rawData;

  const Preset({
    required this.presetId,
    required this.name,
    required this.type,
    required this.brand,
    required this.model,
    required this.layoutVersion,
    required this.commands,
    required this.rawData,
  });

  factory Preset.fromJson(Map<String, dynamic> json) {
    String readString(List<String> keys, {String fallback = ''}) {
      for (final key in keys) {
        final value = json[key];
        if (value != null && value.toString().isNotEmpty) {
          return value.toString();
        }
      }
      return fallback;
    }

    DeviceType parseType(dynamic value) {
      final text = value?.toString().toLowerCase();
      switch (text) {
        case 'fan':
          return DeviceType.fan;
        case 'ac':
        case 'aircon':
          return DeviceType.ac;
        case 'tv':
        default:
          return DeviceType.tv;
      }
    }

    Map<String, String> parseCommands(dynamic value) {
      final Map<String, String> result = {};
      if (value is Map) {
        value.forEach((key, val) {
          if (key != null && val != null) {
            result[key.toString()] = val.toString();
          }
        });
      }
      return result;
    }

    final rawValue = readString(['raw_data', 'rawData'], fallback: '');
    final brandValue = readString(['brand'], fallback: '');
    final modelValue = readString(['model'], fallback: '');
    final layoutVersionValue = readString([
      'layout_version',
      'layoutVersion',
    ], fallback: '');
    return Preset(
      presetId: readString(['preset_id', 'presetId', 'id']),
      name: readString([
        'name',
        'display_name',
        'displayName',
      ], fallback: 'Preset'),
      type: parseType(json['type']),
      brand: brandValue.isEmpty ? null : brandValue,
      model: modelValue.isEmpty ? null : modelValue,
      layoutVersion: layoutVersionValue.isEmpty ? null : layoutVersionValue,
      commands: parseCommands(json['commands']),
      rawData: rawValue.isEmpty ? null : rawValue,
    );
  }
}
