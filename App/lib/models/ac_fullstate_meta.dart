class AcMetaOption {
  const AcMetaOption({
    required this.key,
    required this.label,
    this.type,
    this.setter,
    this.values = const <String, dynamic>{},
    this.value,
  });

  final String key;
  final String label;
  final String? type;
  final String? setter;
  final Map<String, dynamic> values;
  final dynamic value;
}

class AcFullStateMeta {
  const AcFullStateMeta({
    required this.features,
    required this.swingVPositions,
    required this.swingHPositions,
    required this.specialCommands,
  });

  final Map<String, AcMetaOption> features;
  final Map<String, AcMetaOption> swingVPositions;
  final Map<String, AcMetaOption> swingHPositions;
  final Map<String, AcMetaOption> specialCommands;

  bool get isEmpty =>
      features.isEmpty &&
      swingVPositions.isEmpty &&
      swingHPositions.isEmpty &&
      specialCommands.isEmpty;

  static AcFullStateMeta fromJson(Map<String, dynamic> json) {
    return AcFullStateMeta(
      features: _parseOptions(json['features']),
      swingVPositions: _parseOptions(json['swing_v_positions']),
      swingHPositions: _parseOptions(json['swing_h_positions']),
      specialCommands: _parseOptions(json['special_commands']),
    );
  }

  static Map<String, AcMetaOption> _parseOptions(dynamic raw) {
    if (raw is! Map) return const <String, AcMetaOption>{};
    final result = <String, AcMetaOption>{};
    raw.forEach((k, v) {
      final key = k?.toString() ?? '';
      if (key.isEmpty) return;

      if (v is Map) {
        final mapped = Map<String, dynamic>.from(v);
        final label = _firstNonEmptyString(mapped, const [
          'label_vi',
          'label',
          'name',
        ]);
        final type = _firstNonEmptyString(mapped, const ['type']);
        result[key] = AcMetaOption(
          key: key,
          label: label ?? key,
          type: type,
          setter: _firstNonEmptyString(mapped, const ['setter']),
          values: _parseValues(mapped['values']),
          value: mapped['value'],
        );
      } else {
        result[key] = AcMetaOption(key: key, label: key, value: v);
      }
    });
    return result;
  }

  static String? _firstNonEmptyString(
    Map<String, dynamic> data,
    List<String> keys,
  ) {
    for (final key in keys) {
      final value = data[key];
      if (value == null) continue;
      final text = value.toString().trim();
      if (text.isNotEmpty) return text;
    }
    return null;
  }

  static Map<String, dynamic> _parseValues(dynamic raw) {
    if (raw is Map<String, dynamic>) {
      return Map<String, dynamic>.from(raw);
    }
    if (raw is Map) {
      return raw.map((k, v) => MapEntry(k.toString(), v));
    }
    return const <String, dynamic>{};
  }
}
