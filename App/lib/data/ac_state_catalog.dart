class AcStateSelection {
  final String mode;
  final int? temp;
  final String? fan;

  const AcStateSelection({
    required this.mode,
    required this.temp,
    required this.fan,
  });
}

class AcStateFrame {
  const AcStateFrame({
    required this.key,
    required this.mode,
    required this.temp,
    required this.fan,
  });

  final String key;
  final String mode;
  final int? temp;
  final String? fan;

  static final RegExp _statePattern = RegExp(
    r'^(.+?)_(\d{1,2})c_fan_([a-z0-9_]+)$',
  );
  static final RegExp _fanPattern = RegExp(r'^fan_fan_([a-z0-9_]+)$');
  static final RegExp _legacyAutoDryPattern = RegExp(
    r'^(auto|dry)_(\d{1,2})c$',
  );

  static AcStateFrame? tryParse(String key) {
    final state = _statePattern.firstMatch(key);
    if (state != null) {
      final mode = state.group(1);
      final tempText = state.group(2);
      final fan = state.group(3);
      final temp = int.tryParse(tempText ?? '');
      if (mode == null || fan == null || temp == null) return null;
      return AcStateFrame(key: key, mode: mode, temp: temp, fan: fan);
    }

    final legacyAutoDry = _legacyAutoDryPattern.firstMatch(key);
    if (legacyAutoDry != null) {
      final mode = legacyAutoDry.group(1);
      final tempText = legacyAutoDry.group(2);
      final temp = int.tryParse(tempText ?? '');
      if (mode == null || temp == null) return null;
      return AcStateFrame(key: key, mode: mode, temp: temp, fan: 'auto0');
    }

    final fan = _fanPattern.firstMatch(key);
    if (fan != null) {
      final fanSpeed = fan.group(1);
      if (fanSpeed == null) return null;
      return AcStateFrame(key: key, mode: 'fan', temp: null, fan: fanSpeed);
    }

    return null;
  }
}

class AcStateCatalog {
  const AcStateCatalog._({
    required this.frames,
    required this.frameKeys,
    required this.modes,
    required this.tempsByMode,
    required this.fansByMode,
  });

  final List<AcStateFrame> frames;
  final Set<String> frameKeys;
  final List<String> modes;
  final Map<String, List<int>> tempsByMode;
  final Map<String, List<String>> fansByMode;

  static const List<String> _modeOrder = <String>[
    'auto',
    'auto_dehumidify',
    'cool',
    'dry',
    'dehumidify',
    'dry_cool',
    'condensation_control',
    'quick_laundry',
    'heat',
    'fan',
  ];

  static const List<String> _fanOrder = <String>[
    'auto',
    'auto0',
    'auto2',
    'lowest',
    'min',
    'low',
    'med',
    'medium',
    'high',
    'highest',
    'max',
    'quiet',
    'silent',
    'econo',
    'turbo',
  ];

  static AcStateCatalog? fromKeys(Set<String> keys) {
    final frames = <AcStateFrame>[];
    for (final key in keys) {
      final parsed = AcStateFrame.tryParse(key);
      if (parsed != null) frames.add(parsed);
    }
    if (frames.length < 4) return null;

    final modeSet = <String>{};
    final tempMap = <String, Set<int>>{};
    final fanMap = <String, Set<String>>{};

    for (final frame in frames) {
      modeSet.add(frame.mode);
      if (frame.temp != null) {
        tempMap.putIfAbsent(frame.mode, () => <int>{}).add(frame.temp!);
      }
      if (frame.fan != null && frame.fan!.isNotEmpty) {
        fanMap.putIfAbsent(frame.mode, () => <String>{}).add(frame.fan!);
      }
    }

    final modes = modeSet.toList()
      ..sort((a, b) {
        final ia = _modeOrder.indexOf(a);
        final ib = _modeOrder.indexOf(b);
        if (ia < 0 && ib < 0) return a.compareTo(b);
        if (ia < 0) return 1;
        if (ib < 0) return -1;
        return ia.compareTo(ib);
      });

    final tempsByMode = <String, List<int>>{};
    tempMap.forEach((mode, temps) {
      final sorted = temps.toList()..sort();
      tempsByMode[mode] = sorted;
    });

    final fansByMode = <String, List<String>>{};
    fanMap.forEach((mode, fans) {
      final sorted = fans.toList()
        ..sort((a, b) {
          final ia = _fanOrder.indexOf(a);
          final ib = _fanOrder.indexOf(b);
          if (ia < 0 && ib < 0) return a.compareTo(b);
          if (ia < 0) return 1;
          if (ib < 0) return -1;
          return ia.compareTo(ib);
        });
      fansByMode[mode] = sorted;
    });

    return AcStateCatalog._(
      frames: frames,
      frameKeys: frames.map((f) => f.key).toSet(),
      modes: modes,
      tempsByMode: tempsByMode,
      fansByMode: fansByMode,
    );
  }

  String get preferredMode => modes.contains('cool') ? 'cool' : modes.first;

  List<int> tempsForMode(String mode) => tempsByMode[mode] ?? const <int>[];
  List<String> fansForMode(String mode) => fansByMode[mode] ?? const <String>[];

  int? preferredTempForMode(String mode) {
    final temps = tempsForMode(mode);
    if (temps.isEmpty) return null;
    if (temps.contains(25)) return 25;
    var best = temps.first;
    var bestDelta = (best - 25).abs();
    for (final temp in temps.skip(1)) {
      final delta = (temp - 25).abs();
      if (delta < bestDelta) {
        best = temp;
        bestDelta = delta;
      }
    }
    return best;
  }

  String? preferredFanForMode(String mode) {
    final fans = fansForMode(mode);
    if (fans.isEmpty) return null;
    if (fans.contains('auto')) return 'auto';
    if (fans.contains('auto0')) return 'auto0';
    return fans.first;
  }

  AcStateSelection normalize({required String mode, int? temp, String? fan}) {
    final resolvedMode = modes.contains(mode) ? mode : preferredMode;
    final modeTemps = tempsForMode(resolvedMode);
    final modeFans = fansForMode(resolvedMode);

    final resolvedTemp = modeTemps.isEmpty
        ? null
        : (modeTemps.contains(temp)
              ? temp
              : preferredTempForMode(resolvedMode));
    final resolvedFan = modeFans.isEmpty
        ? null
        : (modeFans.contains(fan) ? fan : preferredFanForMode(resolvedMode));

    return AcStateSelection(
      mode: resolvedMode,
      temp: resolvedTemp,
      fan: resolvedFan,
    );
  }

  String? keyFor({required String mode, int? temp, String? fan}) {
    final normalized = normalize(mode: mode, temp: temp, fan: fan);
    final direct = frames.where(
      (frame) =>
          frame.mode == normalized.mode &&
          frame.temp == normalized.temp &&
          frame.fan == normalized.fan,
    );
    if (direct.isNotEmpty) return direct.first.key;

    final byMode = frames
        .where((frame) => frame.mode == normalized.mode)
        .toList();
    if (byMode.isEmpty) return null;
    byMode.sort((a, b) {
      final da = _distance(a, normalized);
      final db = _distance(b, normalized);
      return da.compareTo(db);
    });
    return byMode.first.key;
  }

  int _distance(AcStateFrame frame, AcStateSelection target) {
    var score = 0;
    if (target.temp != null) {
      if (frame.temp == null) {
        score += 200;
      } else {
        score += (frame.temp! - target.temp!).abs() * 10;
      }
    }
    if (target.fan != null) {
      if (frame.fan == null) {
        score += 50;
      } else {
        score += _fanDistance(frame.fan!, target.fan!);
      }
    }
    return score;
  }

  int _fanDistance(String a, String b) {
    final ia = _fanOrder.indexOf(a);
    final ib = _fanOrder.indexOf(b);
    if (ia < 0 || ib < 0) return a == b ? 0 : 20;
    return (ia - ib).abs();
  }
}
