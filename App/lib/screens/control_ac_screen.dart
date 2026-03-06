import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/ac_state_catalog.dart';
import '../data/ac_state_labels.dart';
import '../models/ac_fullstate_meta.dart';
import '../models/device.dart';
import '../services/api_client.dart';
import '../widgets/app_scaffold.dart';
import '../widgets/command_button.dart';
import 'learn_command_screen.dart';
import 'voice_mapping_screen.dart';

class ControlAcScreen extends StatefulWidget {
  final Device device;

  const ControlAcScreen({super.key, required this.device});

  @override
  State<ControlAcScreen> createState() => _ControlAcScreenState();
}

class _ControlAcScreenState extends State<ControlAcScreen> {
  bool _loadingCommands = true;
  bool _sending = false;
  String? _loadError;

  Set<String> _commandKeys = <String>{};
  Map<String, String> _commandFormats = <String, String>{};
  AcStateCatalog? _frameCatalog;
  AcFullStateMeta? _fullStateMeta;
  Map<String, String> _featureCommandByOption = <String, String>{};
  Map<String, String> _swingVCommandByOption = <String, String>{};
  Map<String, String> _swingHCommandByOption = <String, String>{};
  Map<String, dynamic> _featureValueByOption = <String, dynamic>{};
  Map<String, String> _metaLabelByCommand = <String, String>{};
  Set<String> _metaCommandKeys = <String>{};

  String _selectedMode = 'cool';
  String? _selectedFan = 'auto';
  int? _selectedTemp = 25;

  @override
  void initState() {
    super.initState();
    _loadCommands();
  }

  Future<void> _loadCommands() async {
    setState(() {
      _loadingCommands = true;
      _loadError = null;
    });

    try {
      final api = context.read<ApiClient>();
      final commandFormats = await api.fetchCommandFormats(
        widget.device.deviceId,
      );
      final commandKeys = commandFormats.keys.toSet();
      final frameCatalog = AcStateCatalog.fromKeys(commandKeys);
      AcFullStateMeta? fullStateMeta;
      final featureCommandByOption = <String, String>{};
      final swingVCommandByOption = <String, String>{};
      final swingHCommandByOption = <String, String>{};
      final featureValueByOption = <String, dynamic>{};
      final metaLabelByCommand = <String, String>{};
      final metaCommandKeys = <String>{};

      var selectedMode = _selectedMode;
      var selectedTemp = _selectedTemp;
      var selectedFan = _selectedFan;
      if (frameCatalog != null) {
        selectedMode = frameCatalog.preferredMode;
        selectedTemp = frameCatalog.preferredTempForMode(selectedMode);
        selectedFan = frameCatalog.preferredFanForMode(selectedMode);
        final normalized = frameCatalog.normalize(
          mode: selectedMode,
          temp: selectedTemp,
          fan: selectedFan,
        );
        selectedMode = normalized.mode;
        selectedTemp = normalized.temp;
        selectedFan = normalized.fan;
      }

      final presetId = widget.device.presetId ?? '';
      if (presetId.isNotEmpty) {
        fullStateMeta = await api.fetchPresetFullStateMeta(presetId);
        if (fullStateMeta != null) {
          final loweredKeys = _lowerKeyIndex(commandKeys);
          for (final entry in fullStateMeta.features.entries) {
            final initialValue = _defaultFeatureValue(entry.value);
            if (initialValue != null) {
              featureValueByOption[entry.key] = initialValue;
            }
            final commandKey = _resolveFeatureCommandKey(
              entry.key,
              commandKeys,
              loweredKeys,
            );
            if (commandKey == null) continue;
            featureCommandByOption[entry.key] = commandKey;
            metaLabelByCommand[commandKey] = entry.value.label;
            metaCommandKeys.add(commandKey);
          }
          for (final entry in fullStateMeta.swingVPositions.entries) {
            final commandKey = _resolveSwingPositionCommandKey(
              'v',
              entry.key,
              commandKeys,
              loweredKeys,
            );
            if (commandKey == null) continue;
            swingVCommandByOption[entry.key] = commandKey;
            metaLabelByCommand[commandKey] = entry.value.label;
            metaCommandKeys.add(commandKey);
          }
          for (final entry in fullStateMeta.swingHPositions.entries) {
            final commandKey = _resolveSwingPositionCommandKey(
              'h',
              entry.key,
              commandKeys,
              loweredKeys,
            );
            if (commandKey == null) continue;
            swingHCommandByOption[entry.key] = commandKey;
            metaLabelByCommand[commandKey] = entry.value.label;
            metaCommandKeys.add(commandKey);
          }
        }
      }

      if (!mounted) return;
      setState(() {
        _commandKeys = commandKeys;
        _commandFormats = commandFormats;
        _frameCatalog = frameCatalog;
        _fullStateMeta = fullStateMeta;
        _featureCommandByOption = featureCommandByOption;
        _swingVCommandByOption = swingVCommandByOption;
        _swingHCommandByOption = swingHCommandByOption;
        _featureValueByOption = featureValueByOption;
        _metaLabelByCommand = metaLabelByCommand;
        _metaCommandKeys = metaCommandKeys;
        _loadingCommands = false;
        _selectedMode = selectedMode;
        _selectedTemp = selectedTemp;
        _selectedFan = selectedFan;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loadingCommands = false;
        _loadError = e.toString();
      });
    }
  }

  int? _neighborTemp(List<int> temps, int? current, {required bool next}) {
    if (temps.isEmpty) return null;
    if (current == null) return temps.first;
    final sorted = [...temps]..sort();
    final index = sorted.indexOf(current);
    if (index < 0) return sorted.first;
    final targetIndex = next ? index + 1 : index - 1;
    if (targetIndex < 0 || targetIndex >= sorted.length) return null;
    return sorted[targetIndex];
  }

  String? _firstAvailable(List<String> keys) {
    for (final key in keys) {
      if (_commandKeys.contains(key)) return key;
    }
    return null;
  }

  String? _resolvePowerOnCommandKey(AcStateCatalog? catalog) {
    final direct = _firstAvailable(const ['power_on', 'turn_on', 'on']);
    if (direct != null) return direct;
    if (catalog == null) return null;
    return catalog.keyFor(
      mode: _selectedMode,
      temp: _selectedTemp,
      fan: _selectedFan,
    );
  }

  String? _resolvePowerOffCommandKey() {
    final direct = _firstAvailable(const ['power_off', 'turn_off', 'off']);
    if (direct != null) return direct;
    return _firstAvailable(const ['power']);
  }

  Future<bool> _sendCommand(
    BuildContext context,
    String commandKey, {
    Map<String, dynamic>? extra,
    String? successLabel,
  }) async {
    if (_sending) return false;
    setState(() => _sending = true);
    final api = context.read<ApiClient>();
    try {
      if (widget.device.isPreset) {
        await api.send(
          deviceId: widget.device.deviceId,
          commandKey: commandKey,
          extra: extra,
        );
      } else {
        if (extra != null && extra.isNotEmpty) {
          throw Exception('Custom device không hỗ trợ extra state');
        }
        await api.sendLearned(
          deviceId: widget.device.deviceId,
          commandKey: commandKey,
        );
      }
      if (!context.mounted) return false;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Đã gửi lệnh ${successLabel ?? commandKey}')),
      );
      return true;
    } catch (e) {
      if (!context.mounted) return false;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Gửi lệnh thất bại: $e')));
      return false;
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _sendSelectedState(
    BuildContext context,
    AcStateCatalog catalog,
  ) async {
    final commandKey = catalog.keyFor(
      mode: _selectedMode,
      temp: _selectedTemp,
      fan: _selectedFan,
    );
    if (commandKey == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Không tìm thấy lệnh cho trạng thái đã chọn.'),
        ),
      );
      return;
    }
    await _sendCommand(context, commandKey);
  }

  dynamic _lookupMetaValue(
    Map<String, dynamic> values,
    List<String> candidates,
  ) {
    for (final key in candidates) {
      if (values.containsKey(key)) return values[key];
    }

    final normalized = <String, dynamic>{};
    values.forEach((k, v) {
      normalized[_normalizeToken(k)] = v;
    });
    for (final key in candidates) {
      final token = _normalizeToken(key);
      if (normalized.containsKey(token)) return normalized[token];
    }
    return null;
  }

  bool? _toBoolValue(dynamic value) {
    if (value is bool) return value;
    if (value is num) return value != 0;
    if (value is String) {
      final token = value.trim().toLowerCase();
      if (token.isEmpty) return null;
      if (const {'1', 'true', 'on', 'yes', 'enabled'}.contains(token)) {
        return true;
      }
      if (const {'0', 'false', 'off', 'no', 'disabled'}.contains(token)) {
        return false;
      }
    }
    return null;
  }

  dynamic _featureOnValue(AcMetaOption option) {
    return _lookupMetaValue(option.values, const [
      'on',
      'true',
      'enabled',
      '1',
    ]);
  }

  dynamic _featureOffValue(AcMetaOption option) {
    return _lookupMetaValue(option.values, const [
      'off',
      'false',
      'disabled',
      '0',
    ]);
  }

  dynamic _defaultFeatureValue(AcMetaOption option) {
    final off = _featureOffValue(option);
    if (off != null) return off;
    if (option.value != null) return option.value;
    final type = (option.type ?? '').toLowerCase();
    if (type == 'bool' || type == 'toggle' || type == 'boolean') {
      return false;
    }
    final on = _featureOnValue(option);
    if (on != null) return on;
    return null;
  }

  dynamic _currentFeatureValue(String featureKey, AcMetaOption option) {
    if (_featureValueByOption.containsKey(featureKey)) {
      return _featureValueByOption[featureKey];
    }
    return _defaultFeatureValue(option);
  }

  String _featureStateLabelByValue(AcMetaOption option, dynamic value) {
    final on = _featureOnValue(option);
    if (on != null && value == on) return 'Bật';
    final off = _featureOffValue(option);
    if (off != null && value == off) return 'Tắt';
    final boolValue = _toBoolValue(value);
    if (boolValue != null) return boolValue ? 'Bật' : 'Tắt';
    final text = value?.toString().trim() ?? '';
    if (text.isNotEmpty) return text;
    return 'On/Off';
  }

  String _featureStateLabel(String featureKey, AcMetaOption option) {
    final value = _currentFeatureValue(featureKey, option);
    return _featureStateLabelByValue(option, value);
  }

  Map<String, dynamic>? _nextFeatureExtra(
    String featureKey,
    AcMetaOption option,
  ) {
    final on = _featureOnValue(option);
    final off = _featureOffValue(option);
    if (on == null && off == null) return null;

    final current = _currentFeatureValue(featureKey, option);
    final dynamic nextValue;
    if (on != null && off != null) {
      nextValue = current == on ? off : on;
    } else {
      nextValue = on ?? off;
    }
    return <String, dynamic>{featureKey: nextValue};
  }

  bool _canSendFeatureViaState(
    AcStateCatalog? catalog,
    String featureKey,
    AcMetaOption option,
  ) {
    if (!widget.device.isPreset || catalog == null) return false;
    if (_nextFeatureExtra(featureKey, option) == null) return false;
    final stateCommand = catalog.keyFor(
      mode: _selectedMode,
      temp: _selectedTemp,
      fan: _selectedFan,
    );
    return stateCommand != null;
  }

  Future<void> _toggleFeatureViaState(
    BuildContext context,
    AcStateCatalog catalog,
    String featureKey,
    AcMetaOption option,
  ) async {
    final commandKey = catalog.keyFor(
      mode: _selectedMode,
      temp: _selectedTemp,
      fan: _selectedFan,
    );
    if (commandKey == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Không tìm thấy lệnh state để gửi feature.'),
        ),
      );
      return;
    }

    final extra = _nextFeatureExtra(featureKey, option);
    if (extra == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Feature ${option.label} chưa có giá trị on/off.'),
        ),
      );
      return;
    }

    final nextValue = extra[featureKey];
    final sent = await _sendCommand(
      context,
      commandKey,
      extra: extra,
      successLabel:
          '${option.label} ${_featureStateLabelByValue(option, nextValue)}',
    );
    if (sent && mounted) {
      setState(() {
        _featureValueByOption[featureKey] = nextValue;
      });
    }
  }

  void _syncStateForMode(
    AcStateCatalog catalog, {
    String? mode,
    int? temp,
    String? fan,
  }) {
    final normalized = catalog.normalize(
      mode: mode ?? _selectedMode,
      temp: temp ?? _selectedTemp,
      fan: fan ?? _selectedFan,
    );
    setState(() {
      _selectedMode = normalized.mode;
      _selectedTemp = normalized.temp;
      _selectedFan = normalized.fan;
    });
  }

  String _normalizeToken(String input) {
    final lowered = input.trim().toLowerCase();
    if (lowered.isEmpty) return '';
    return lowered
        .replaceAll(RegExp(r'[^a-z0-9]+'), '_')
        .replaceAll(RegExp(r'_+'), '_')
        .replaceAll(RegExp(r'^_+|_+$'), '');
  }

  Map<String, String> _lowerKeyIndex(Set<String> commandKeys) {
    final index = <String, String>{};
    for (final key in commandKeys) {
      index[_normalizeToken(key)] = key;
    }
    return index;
  }

  String? _firstKeyMatch(
    Map<String, String> loweredKeys,
    Iterable<String> candidates,
  ) {
    for (final candidate in candidates) {
      final normalized = _normalizeToken(candidate);
      final found = loweredKeys[normalized];
      if (found != null) return found;
    }
    return null;
  }

  bool _isSwingLikeKey(String key) {
    final lowered = key.toLowerCase();
    return lowered.contains('swing') ||
        lowered.contains('vane') ||
        lowered.contains('louver');
  }

  String? _resolveFeatureCommandKey(
    String featureKey,
    Set<String> commandKeys,
    Map<String, String> loweredKeys,
  ) {
    final feature = _normalizeToken(featureKey);
    if (feature.isEmpty) return null;

    final direct = _firstKeyMatch(loweredKeys, <String>[
      feature,
      'cmd_$feature',
      'btn_$feature',
      'button_$feature',
      'toggle_$feature',
      '${feature}_toggle',
    ]);
    if (direct != null) return direct;

    for (final key in commandKeys) {
      final lowered = _normalizeToken(key);
      if ((lowered.startsWith('cmd_') ||
              lowered.startsWith('btn_') ||
              lowered.startsWith('button_') ||
              lowered.startsWith('toggle_')) &&
          lowered.endsWith('_$feature')) {
        return key;
      }
    }
    return null;
  }

  String? _resolveSwingPositionCommandKey(
    String axis,
    String positionKey,
    Set<String> commandKeys,
    Map<String, String> loweredKeys,
  ) {
    final normalizedAxis = axis == 'h' ? 'h' : 'v';
    final token = _normalizeToken(positionKey);
    if (token.isEmpty) return null;

    final direct = _firstKeyMatch(loweredKeys, <String>[
      'swing_${normalizedAxis}_$token',
      '${normalizedAxis}_swing_$token',
      'swing${normalizedAxis}_$token',
      'cmd_swing_${normalizedAxis}_$token',
      'btn_swing_${normalizedAxis}_$token',
      'button_swing_${normalizedAxis}_$token',
      'toggle_swing_${normalizedAxis}_$token',
      '${normalizedAxis}_vane_$token',
      '${normalizedAxis}_louver_$token',
    ]);
    if (direct != null) return direct;

    for (final key in commandKeys) {
      final lowered = _normalizeToken(key);
      if (!_isSwingLikeKey(lowered) || !lowered.contains(token)) continue;
      if (normalizedAxis == 'v') {
        if (lowered.contains('_v_') ||
            lowered.contains('vert') ||
            lowered.contains('vertical') ||
            lowered.contains('up') ||
            lowered.contains('down')) {
          return key;
        }
      } else {
        if (lowered.contains('_h_') ||
            lowered.contains('horiz') ||
            lowered.contains('horizontal') ||
            lowered.contains('left') ||
            lowered.contains('right')) {
          return key;
        }
      }
    }

    for (final key in commandKeys) {
      final lowered = _normalizeToken(key);
      if (_isSwingLikeKey(lowered) && lowered.contains(token)) {
        return key;
      }
    }
    return null;
  }

  List<String> _directCommandKeys() {
    final keys = _commandKeys.toList();
    final frameCatalog = _frameCatalog;
    if (frameCatalog != null) {
      keys.removeWhere(frameCatalog.frameKeys.contains);
    }
    if (_metaCommandKeys.isNotEmpty) {
      keys.removeWhere(_metaCommandKeys.contains);
    }
    keys.sort((a, b) {
      final pa = _priorityForKey(a);
      final pb = _priorityForKey(b);
      if (pa != pb) return pa.compareTo(pb);
      final fa = _commandFormats[a] ?? '';
      final fb = _commandFormats[b] ?? '';
      if (fa != fb) {
        if (fa == 'raw') return -1;
        if (fb == 'raw') return 1;
      }
      return a.compareTo(b);
    });
    return keys;
  }

  int _priorityForKey(String key) {
    const fixedPriority = <String, int>{
      'power_on': 0,
      'power_off': 1,
      'power': 2,
      'temp_down': 10,
      'temp_up': 11,
      'mode': 20,
      'fan_speed': 30,
      'swing': 40,
      'sleep': 50,
      'timer': 60,
      'extra': 70,
    };
    final fixed = fixedPriority[key];
    if (fixed != null) return fixed;
    if (key.startsWith('temp_')) return 12;
    if (key.startsWith('mode_')) return 21;
    if (key.startsWith('fan_')) return 31;
    return 99;
  }

  String _modeLabel(String mode) {
    return acModeLabel(mode);
  }

  String _fanLabel(String? fan) {
    return acFanLabel(fan);
  }

  String _labelForKey(String key) {
    final metaLabel = _metaLabelByCommand[key];
    if (metaLabel != null && metaLabel.isNotEmpty) return metaLabel;

    final frame = AcStateFrame.tryParse(key);
    if (frame != null) {
      final parts = <String>[_modeLabel(frame.mode)];
      if (frame.temp != null) parts.add('${frame.temp}C');
      if (frame.fan != null) parts.add(_fanLabel(frame.fan));
      return parts.join(' ');
    }

    const labels = <String, String>{
      'power': 'Nguồn',
      'power_on': 'Bật',
      'power_off': 'Tắt',
      'temp_up': 'Tăng nhiệt',
      'temp_down': 'Giảm nhiệt',
      'mode': 'Chế độ',
      'mode_auto': 'Mode Auto',
      'mode_cool': 'Mode Làm lạnh',
      'mode_heat': 'Mode Sưởi',
      'mode_dry': 'Mode Hút ẩm',
      'mode_fan': 'Mode Quạt',
      'fan_speed': 'Tốc độ quạt',
      'fan_auto': 'Quạt Auto',
      'fan_low': 'Quạt nhẹ',
      'fan_med': 'Quạt vừa',
      'fan_high': 'Quạt mạnh',
      'fan_max': 'Quạt mạnh',
      'swing': 'Hướng gió',
      'swing_h': 'Đảo ngang',
      'swing_v': 'Đảo dọc',
      'sleep': 'Ngủ',
      'timer': 'Hẹn giờ',
      'timer_on': 'Hẹn giờ bật',
      'timer_off': 'Hẹn giờ tắt',
      'extra': 'Thêm',
      'off': 'Tắt',
    };
    final known = labels[key];
    if (known != null) return known;

    final tempMatch = RegExp(r'^temp_(\d+)$').firstMatch(key);
    if (tempMatch != null) return '${tempMatch.group(1)}C';

    final modeMatch = RegExp(r'^mode_(.+)$').firstMatch(key);
    if (modeMatch != null && modeMatch.group(1) != null) {
      return 'Mode ${_modeLabel(modeMatch.group(1)!)}';
    }

    final fanMatch = RegExp(r'^fan_(.+)$').firstMatch(key);
    if (fanMatch != null && fanMatch.group(1) != null) {
      return 'Quạt ${_fanLabel(fanMatch.group(1))}';
    }

    return key
        .split('_')
        .map((part) {
          if (part.isEmpty) return part;
          return '${part[0].toUpperCase()}${part.substring(1)}';
        })
        .join(' ');
  }

  IconData _iconForKey(String key) {
    if (key.contains('power') || key == 'off') return Icons.power_settings_new;
    if (key == 'temp_up') return Icons.arrow_upward;
    if (key == 'temp_down') return Icons.arrow_downward;
    if (key.startsWith('temp_')) return Icons.ac_unit;
    if (key.startsWith('mode')) return Icons.ac_unit;
    if (key.startsWith('fan') || key == 'fan_speed') return Icons.air;
    if (key.startsWith('swing')) return Icons.swap_vert;
    if (key.startsWith('timer')) return Icons.timer;
    if (key == 'sleep') return Icons.nights_stay;
    return Icons.tune;
  }

  Widget _buildMetaSection({
    required BuildContext context,
    required String title,
    required Map<String, AcMetaOption> options,
    required Map<String, String> commandByOption,
    required IconData icon,
  }) {
    if (options.isEmpty) return const SizedBox.shrink();
    final missingCount = options.length - commandByOption.length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title),
        const SizedBox(height: 6),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final entry in options.entries)
              if (commandByOption.containsKey(entry.key))
                ActionChip(
                  avatar: Icon(icon, size: 16),
                  label: Text(entry.value.label),
                  onPressed: _sending
                      ? null
                      : () =>
                            _sendCommand(context, commandByOption[entry.key]!),
                )
              else
                Chip(
                  avatar: Icon(icon, size: 16),
                  label: Text(entry.value.label),
                ),
          ],
        ),
        if (missingCount > 0) ...[
          const SizedBox(height: 6),
          Text(
            '$missingCount mục chỉ có metadata, chưa có command key để gửi.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: Theme.of(context).colorScheme.onSurfaceVariant,
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildFeatureSection({
    required BuildContext context,
    required AcStateCatalog? frameCatalog,
    required Map<String, AcMetaOption> options,
    required Map<String, String> commandByOption,
  }) {
    if (options.isEmpty) return const SizedBox.shrink();

    var unresolvedCount = 0;
    final chips = <Widget>[];
    for (final entry in options.entries) {
      final optionKey = entry.key;
      final option = entry.value;
      final commandKey = commandByOption[optionKey];

      if (commandKey != null) {
        chips.add(
          ActionChip(
            avatar: const Icon(Icons.tune, size: 16),
            label: Text(option.label),
            onPressed: _sending
                ? null
                : () => _sendCommand(context, commandKey),
          ),
        );
        continue;
      }

      final canFallback = _canSendFeatureViaState(
        frameCatalog,
        optionKey,
        option,
      );
      if (canFallback && frameCatalog != null) {
        chips.add(
          ActionChip(
            avatar: const Icon(Icons.tune, size: 16),
            label: Text(
              '${option.label}: ${_featureStateLabel(optionKey, option)}',
            ),
            onPressed: _sending
                ? null
                : () => _toggleFeatureViaState(
                    context,
                    frameCatalog,
                    optionKey,
                    option,
                  ),
          ),
        );
      } else {
        unresolvedCount += 1;
        chips.add(
          Chip(
            avatar: const Icon(Icons.tune, size: 16),
            label: Text(option.label),
          ),
        );
      }
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Tính năng'),
        const SizedBox(height: 6),
        Wrap(spacing: 8, runSpacing: 8, children: chips),
        if (unresolvedCount > 0) ...[
          const SizedBox(height: 6),
          Text(
            '$unresolvedCount tính năng chỉ có metadata, chưa có cách gửi.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: Theme.of(context).colorScheme.onSurfaceVariant,
            ),
          ),
        ],
      ],
    );
  }

  String _selectedStateText() {
    final parts = <String>[_modeLabel(_selectedMode)];
    if (_selectedTemp != null) parts.add('${_selectedTemp}C');
    if (_selectedFan != null && _selectedFan!.isNotEmpty) {
      parts.add(_fanLabel(_selectedFan));
    }
    return parts.join(' - ');
  }

  @override
  Widget build(BuildContext context) {
    final frameCatalog = _frameCatalog;
    final directKeys = _directCommandKeys();
    final selectedStateCommand = frameCatalog?.keyFor(
      mode: _selectedMode,
      temp: _selectedTemp,
      fan: _selectedFan,
    );
    final selectedStateFormat = selectedStateCommand == null
        ? null
        : _commandFormats[selectedStateCommand];
    final powerOnCommandKey = _resolvePowerOnCommandKey(frameCatalog);
    final powerOffCommandKey = _resolvePowerOffCommandKey();
    final modeTemps =
        frameCatalog?.tempsForMode(_selectedMode) ?? const <int>[];
    final modeFans =
        frameCatalog?.fansForMode(_selectedMode) ?? const <String>[];
    final fullStateMeta = _fullStateMeta;
    final featureOptions =
        fullStateMeta?.features ?? const <String, AcMetaOption>{};
    final swingVOptions =
        fullStateMeta?.swingVPositions ?? const <String, AcMetaOption>{};
    final swingHOptions =
        fullStateMeta?.swingHPositions ?? const <String, AcMetaOption>{};

    return AppScaffold(
      title: widget.device.name,
      actions: [
        IconButton(
          icon: const Icon(Icons.record_voice_over),
          tooltip: 'Voice mapping',
          onPressed: () {
            Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => VoiceMappingScreen(device: widget.device),
              ),
            );
          },
        ),
        IconButton(
          icon: const Icon(Icons.school),
          onPressed: widget.device.isPreset
              ? null
              : () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => LearnCommandScreen(device: widget.device),
                    ),
                  );
                },
        ),
      ],
      body: _loadingCommands
          ? const Center(child: CircularProgressIndicator())
          : Padding(
              padding: const EdgeInsets.all(16),
              child: ListView(
                children: [
                  if (_loadError != null) ...[
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Text(
                          'Không tải được danh sách lệnh: $_loadError',
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                  ],
                  if (frameCatalog != null) ...[
                    Text(
                      'Trạng thái điều hòa',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: 8),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              _selectedStateText(),
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            const SizedBox(height: 12),
                            const Text('Mode'),
                            const SizedBox(height: 6),
                            Wrap(
                              spacing: 8,
                              runSpacing: 8,
                              children: [
                                for (final mode in frameCatalog.modes)
                                  ChoiceChip(
                                    label: Text(_modeLabel(mode)),
                                    selected: _selectedMode == mode,
                                    onSelected: _sending
                                        ? null
                                        : (selected) {
                                            if (!selected) return;
                                            _syncStateForMode(
                                              frameCatalog,
                                              mode: mode,
                                            );
                                          },
                                  ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            if (modeTemps.isNotEmpty) ...[
                              const Text('Nhiệt độ'),
                              const SizedBox(height: 4),
                              Row(
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  IconButton(
                                    onPressed: _sending
                                        ? null
                                        : () {
                                            final prev = _neighborTemp(
                                              modeTemps,
                                              _selectedTemp,
                                              next: false,
                                            );
                                            if (prev != null) {
                                              _syncStateForMode(
                                                frameCatalog,
                                                temp: prev,
                                              );
                                            }
                                          },
                                    icon: const Icon(
                                      Icons.remove_circle_outline,
                                    ),
                                  ),
                                  Text(
                                    _selectedTemp == null
                                        ? '--'
                                        : '${_selectedTemp}C',
                                    style: Theme.of(
                                      context,
                                    ).textTheme.headlineSmall,
                                  ),
                                  IconButton(
                                    onPressed: _sending
                                        ? null
                                        : () {
                                            final next = _neighborTemp(
                                              modeTemps,
                                              _selectedTemp,
                                              next: true,
                                            );
                                            if (next != null) {
                                              _syncStateForMode(
                                                frameCatalog,
                                                temp: next,
                                              );
                                            }
                                          },
                                    icon: const Icon(Icons.add_circle_outline),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 8),
                              DropdownButtonFormField<int>(
                                initialValue: modeTemps.contains(_selectedTemp)
                                    ? _selectedTemp
                                    : modeTemps.first,
                                decoration: const InputDecoration(
                                  border: OutlineInputBorder(),
                                  labelText: 'Chọn nhiệt độ',
                                ),
                                items: modeTemps
                                    .map(
                                      (temp) => DropdownMenuItem<int>(
                                        value: temp,
                                        child: Text('$temp C'),
                                      ),
                                    )
                                    .toList(),
                                onChanged: _sending
                                    ? null
                                    : (value) {
                                        if (value == null) return;
                                        _syncStateForMode(
                                          frameCatalog,
                                          temp: value,
                                        );
                                      },
                              ),
                              const SizedBox(height: 8),
                            ],
                            if (modeFans.isNotEmpty) ...[
                              const Text('Quạt'),
                              const SizedBox(height: 6),
                              Wrap(
                                spacing: 8,
                                runSpacing: 8,
                                children: [
                                  for (final fan in modeFans)
                                    ChoiceChip(
                                      label: Text(_fanLabel(fan)),
                                      selected: _selectedFan == fan,
                                      onSelected: _sending
                                          ? null
                                          : (selected) {
                                              if (!selected) return;
                                              _syncStateForMode(
                                                frameCatalog,
                                                fan: fan,
                                              );
                                            },
                                    ),
                                ],
                              ),
                              const SizedBox(height: 12),
                            ],
                            if (featureOptions.isNotEmpty) ...[
                              _buildFeatureSection(
                                context: context,
                                frameCatalog: frameCatalog,
                                options: featureOptions,
                                commandByOption: _featureCommandByOption,
                              ),
                              const SizedBox(height: 12),
                            ],
                            if (swingVOptions.isNotEmpty) ...[
                              _buildMetaSection(
                                context: context,
                                title: 'Đảo gió dọc',
                                options: swingVOptions,
                                commandByOption: _swingVCommandByOption,
                                icon: Icons.swap_vert,
                              ),
                              const SizedBox(height: 12),
                            ],
                            if (swingHOptions.isNotEmpty) ...[
                              _buildMetaSection(
                                context: context,
                                title: 'Đảo gió ngang',
                                options: swingHOptions,
                                commandByOption: _swingHCommandByOption,
                                icon: Icons.swap_horiz,
                              ),
                              const SizedBox(height: 12),
                            ],
                            if (selectedStateFormat == 'protocol') ...[
                              Text(
                                'Lưu ý: state command hiện là protocol. Nếu firmware chưa hỗ trợ AC protocol, cần dùng raw_data.',
                                style: Theme.of(context).textTheme.bodySmall
                                    ?.copyWith(color: Colors.orange.shade800),
                              ),
                              const SizedBox(height: 8),
                            ],
                            Wrap(
                              spacing: 8,
                              runSpacing: 8,
                              children: [
                                FilledButton.icon(
                                  onPressed: _sending
                                      ? null
                                      : () => _sendSelectedState(
                                          context,
                                          frameCatalog,
                                        ),
                                  icon: const Icon(Icons.send),
                                  label: const Text('Gửi trạng thái'),
                                ),
                                if (powerOnCommandKey != null)
                                  FilledButton.icon(
                                    onPressed: _sending
                                        ? null
                                        : () => _sendCommand(
                                            context,
                                            powerOnCommandKey,
                                          ),
                                    icon: const Icon(Icons.power_settings_new),
                                    label: const Text('Bật'),
                                  ),
                                if (powerOffCommandKey != null)
                                  OutlinedButton.icon(
                                    onPressed: _sending
                                        ? null
                                        : () => _sendCommand(
                                            context,
                                            powerOffCommandKey,
                                          ),
                                    icon: const Icon(Icons.power_settings_new),
                                    label: Text(
                                      powerOffCommandKey == 'power'
                                          ? 'Nguồn'
                                          : 'Tắt',
                                    ),
                                  ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],
                  if (directKeys.isNotEmpty) ...[
                    Text(
                      frameCatalog == null
                          ? 'Lệnh điều khiển'
                          : 'Lệnh trực tiếp',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: 8),
                    GridView.builder(
                      shrinkWrap: true,
                      physics: const NeverScrollableScrollPhysics(),
                      itemCount: directKeys.length,
                      gridDelegate:
                          const SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: 3,
                            mainAxisSpacing: 12,
                            crossAxisSpacing: 12,
                          ),
                      itemBuilder: (context, index) {
                        final key = directKeys[index];
                        return CommandButton(
                          label: _labelForKey(key),
                          icon: _iconForKey(key),
                          primary: key.contains('power'),
                          statusLabel: (_commandFormats[key] ?? '').isEmpty
                              ? null
                              : (_commandFormats[key] ?? '').toUpperCase(),
                          statusColor: (_commandFormats[key] ?? '') == 'raw'
                              ? Colors.green.shade700
                              : Theme.of(context).colorScheme.onSurfaceVariant,
                          onTap: () => _sendCommand(context, key),
                        );
                      },
                    ),
                  ],
                  if (frameCatalog == null && directKeys.isEmpty)
                    const Text('Thiết bị chưa có lệnh AC để điều khiển.'),
                ],
              ),
            ),
    );
  }
}
