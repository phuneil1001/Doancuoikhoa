import 'command.dart';

enum DeviceType { fan, ac, tv }

enum DeviceOrigin { preset, custom }

class Device {
  final String deviceId;
  final String name;
  final DeviceType type;
  final String hubId;
  final String? presetId;
  final DeviceOrigin origin;
  final Map<String, Command> commands;

  const Device({
    required this.deviceId,
    required this.name,
    required this.type,
    required this.hubId,
    required this.presetId,
    required this.origin,
    required this.commands,
  });

  factory Device.fromJson(Map<String, dynamic> json) {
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
        case 'air_conditioner':
          return DeviceType.ac;
        case 'tv':
        default:
          return DeviceType.tv;
      }
    }

    DeviceOrigin parseOrigin(dynamic value, {required bool hasPreset}) {
      final text = value?.toString().toLowerCase();
      if (text == 'custom' || text == 'learned') {
        return DeviceOrigin.custom;
      }
      if (text == 'preset') {
        return DeviceOrigin.preset;
      }
      return hasPreset ? DeviceOrigin.preset : DeviceOrigin.custom;
    }

    Map<String, Command> parseCommands(dynamic value) {
      final Map<String, Command> result = {};
      if (value is Map) {
        value.forEach((key, val) {
          if (val is Map) {
            final mapped = Map<String, dynamic>.from(val);
            result[key.toString()] = Command.fromJson(mapped, keyOverride: key.toString());
          }
        });
      } else if (value is List) {
        for (final item in value) {
          if (item is Map<String, dynamic>) {
            final command = Command.fromJson(item);
            result[command.commandKey] = command;
          }
        }
      }
      return result;
    }

    final presetIdValue = readString(['preset_id', 'presetId'], fallback: '');
    final deviceIdValue = readString(['device_id', 'deviceId', 'id']);
    return Device(
      deviceId: deviceIdValue,
      name: readString(['name'], fallback: 'Thiết bị'),
      type: parseType(json['type']),
      hubId: readString(['hub_id', 'hubId'], fallback: deviceIdValue),
      presetId: presetIdValue.isEmpty ? null : presetIdValue,
      origin: parseOrigin(json['origin'], hasPreset: presetIdValue.isNotEmpty),
      commands: parseCommands(json['commands']),
    );
  }

  bool get isPreset => origin == DeviceOrigin.preset;

  String get typeLabel {
    switch (type) {
      case DeviceType.fan:
        return 'Quạt';
      case DeviceType.ac:
        return 'Điều hòa';
      case DeviceType.tv:
        return 'TV';
    }
  }
}
