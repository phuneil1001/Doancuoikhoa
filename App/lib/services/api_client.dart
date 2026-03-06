import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/ac_fullstate_meta.dart';
import '../models/device.dart';
import '../models/ir_hub.dart';
import '../models/ota_models.dart';
import '../models/preset.dart';
import '../state/log_state.dart';
import '../state/settings_state.dart';

class ApiClient {
  ApiClient(this._settings, this._logState, {http.Client? client})
    : _client = client ?? http.Client();

  final SettingsState _settings;
  final LogState _logState;
  final http.Client _client;

  Uri _buildUri(String path, {Map<String, String?>? query}) {
    var base = _settings.apiBaseUrl.trim();
    if (base.isEmpty) {
      throw Exception('Chưa cấu hình IP/URL Flask server.');
    }
    if (!base.startsWith('http://') && !base.startsWith('https://')) {
      base = 'http://$base';
    }
    if (base.endsWith('/')) {
      base = base.substring(0, base.length - 1);
    }
    final uri = Uri.parse('$base$path');
    if (query == null || query.isEmpty) {
      return uri;
    }
    final filtered = <String, String>{};
    query.forEach((key, value) {
      if (value != null && value.isNotEmpty) {
        filtered[key] = value;
      }
    });
    return uri.replace(queryParameters: filtered);
  }

  Future<dynamic> _getJson(String path, {Map<String, String?>? query}) async {
    final uri = _buildUri(path, query: query);
    _logState.addInfo(
      'GET ${uri.path}${uri.query.isEmpty ? '' : '?${uri.query}'}',
    );
    final response = await _client.get(uri);
    _logState.addInfo('? ${response.statusCode} ${uri.path}');
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception('Lỗi ${response.statusCode}: ${response.body}');
    }
    if (response.body.isEmpty) return null;
    return jsonDecode(response.body);
  }

  Future<dynamic> _postJson(String path, Map<String, dynamic> payload) async {
    final uri = _buildUri(path);
    _logState.addInfo('POST ${uri.path}');
    final response = await _client.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(payload),
    );
    _logState.addInfo('? ${response.statusCode} ${uri.path}');
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception('Lỗi ${response.statusCode}: ${response.body}');
    }
    if (response.body.isEmpty) return null;
    return jsonDecode(response.body);
  }

  Future<dynamic> _deleteJson(String path) async {
    final uri = _buildUri(path);
    _logState.addInfo('DELETE ${uri.path}');
    final response = await _client.delete(uri);
    _logState.addInfo('? ${response.statusCode} ${uri.path}');
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception('Lỗi ${response.statusCode}: ${response.body}');
    }
    if (response.body.isEmpty) return null;
    return jsonDecode(response.body);
  }

  List<Map<String, dynamic>> _extractList(dynamic data) {
    if (data is List) {
      return data.whereType<Map<String, dynamic>>().toList();
    }
    if (data is Map<String, dynamic>) {
      final inner = data['data'] ?? data['items'] ?? data['results'];
      if (inner is List) {
        return inner.whereType<Map<String, dynamic>>().toList();
      }
    }
    return [];
  }

  Future<List<IrHub>> fetchHubs() async {
    final data = await _getJson('/api/ir_hubs');
    return _extractList(data).map(IrHub.fromJson).toList();
  }

  Future<List<IrHub>> scanHubs() async {
    final data = await _getJson('/api/ir_hubs/scan');
    return _extractList(data).map(IrHub.fromJson).toList();
  }

  Future<IrHub> createHub({
    required String hubId,
    required String mqttTopic,
    String? name,
  }) async {
    final data = await _postJson('/api/ir_hubs', {
      'hubId': hubId,
      'mqttTopic': mqttTopic,
      'name': name,
    });
    if (data is Map<String, dynamic>) {
      return IrHub.fromJson(data);
    }
    return IrHub(
      hubId: hubId,
      name: name ?? 'Smart IR',
      mqttTopic: mqttTopic,
      lastSeen: null,
      status: '',
    );
  }

  Future<void> deleteHub(String hubId) async {
    final encodedHubId = Uri.encodeComponent(hubId);
    await _deleteJson('/api/ir_hubs/$encodedHubId');
  }

  Future<List<Device>> fetchDevices({String? hubId, String? deviceId}) async {
    final data = await _getJson(
      '/api/devices',
      query: {'hubId': hubId, 'deviceId': deviceId},
    );
    var devices = _extractList(data).map(Device.fromJson).toList();
    if (hubId != null && hubId.isNotEmpty) {
      devices = devices.where((device) => device.hubId == hubId).toList();
    }
    if (deviceId != null && deviceId.isNotEmpty) {
      devices = devices.where((device) => device.deviceId == deviceId).toList();
    }
    return devices;
  }

  Future<List<Preset>> fetchPresets(
    DeviceType type, {
    String? layoutVersion,
  }) async {
    final data = await _getJson(
      '/api/presets',
      query: {'type': type.name, 'layoutVersion': layoutVersion},
    );
    return _extractList(data).map(Preset.fromJson).toList();
  }

  Future<List<String>> fetchPresetCommandKeys(String presetId) async {
    final data = await _getJson('/api/presets/$presetId');
    if (data is! Map<String, dynamic>) return const [];
    final commands = data['commands'];
    if (commands is! List) return const [];

    final keys = <String>{};
    for (final item in commands.whereType<Map<String, dynamic>>()) {
      final key = item['buttonKey'] ?? item['button_key'] ?? item['commandKey'];
      if (key != null && key.toString().isNotEmpty) {
        keys.add(key.toString());
      }
    }
    final sorted = keys.toList()..sort();
    return sorted;
  }

  Future<AcFullStateMeta?> fetchPresetFullStateMeta(String presetId) async {
    final data = await _getJson('/api/presets/$presetId');
    if (data is! Map<String, dynamic>) return null;
    final rawMeta = data['fullstate_meta'];
    if (rawMeta is Map<String, dynamic>) {
      final parsed = AcFullStateMeta.fromJson(rawMeta);
      return parsed.isEmpty ? null : parsed;
    }
    if (rawMeta is Map) {
      final parsed = AcFullStateMeta.fromJson(
        Map<String, dynamic>.from(rawMeta),
      );
      return parsed.isEmpty ? null : parsed;
    }
    return null;
  }

  Future<Map<String, dynamic>?> fetchPresetProtocolMeta(String presetId) async {
    final data = await _getJson('/api/presets/$presetId');
    if (data is! Map<String, dynamic>) return null;
    final commandsRaw = data['commands'];
    if (commandsRaw is! List) return null;

    final protocols = <String>[];
    int? bits;
    for (final item in commandsRaw) {
      if (item is! Map) continue;
      final mapped = item is Map<String, dynamic>
          ? item
          : Map<String, dynamic>.from(item);
      final protocol = (mapped['protocol'] ?? '')
          .toString()
          .trim()
          .toUpperCase();
      if (protocol.isNotEmpty && !protocols.contains(protocol)) {
        protocols.add(protocol);
      }
      if (bits == null) {
        final rawBits = mapped['nbits'];
        if (rawBits is int) {
          bits = rawBits;
        } else if (rawBits is num) {
          bits = rawBits.toInt();
        } else if (rawBits is String) {
          bits = int.tryParse(rawBits.trim());
        }
      }
    }

    return {
      'primaryProtocol': protocols.isNotEmpty ? protocols.first : null,
      'protocols': protocols,
      'bits': bits,
    };
  }

  Future<Device> createDeviceFromPreset({
    required String hubId,
    required String deviceId,
    required String presetId,
    required DeviceType type,
    String? name,
  }) async {
    final data = await _postJson('/api/devices', {
      'deviceId': deviceId,
      'hubId': hubId,
      'name': name,
      'type': type.name,
      'presetId': presetId,
    });
    final resolvedId = data is Map<String, dynamic>
        ? (data['deviceId'] ?? data['device_id'] ?? deviceId).toString()
        : deviceId;
    return Device(
      deviceId: resolvedId,
      name: name ?? 'Thiết bị',
      type: type,
      hubId: hubId,
      presetId: presetId,
      origin: DeviceOrigin.preset,
      commands: const {},
    );
  }

  Future<Device> createCustomDevice({
    required String hubId,
    required String deviceId,
    required String name,
    required DeviceType type,
  }) async {
    final data = await _postJson('/api/devices/custom', {
      'deviceId': deviceId,
      'hubId': hubId,
      'name': name,
      'type': type.name,
    });
    final resolvedId = data is Map<String, dynamic>
        ? (data['deviceId'] ?? data['device_id'] ?? deviceId).toString()
        : deviceId;
    return Device(
      deviceId: resolvedId,
      name: name,
      type: type,
      hubId: hubId,
      presetId: null,
      origin: DeviceOrigin.custom,
      commands: const {},
    );
  }

  Future<void> learnStart({
    required String deviceId,
    required String commandKey,
  }) async {
    await _postJson('/api/learn_start', {
      'deviceId': deviceId,
      'commandKey': commandKey,
    });
  }

  Future<Map<String, dynamic>> fullStateAutoMapStart({
    required String hubId,
    String? requestId,
    String? commandKey,
    String? mapType,
  }) async {
    final payload = <String, dynamic>{'hubId': hubId};
    if (requestId != null && requestId.isNotEmpty) {
      payload['requestId'] = requestId;
    }
    if (commandKey != null && commandKey.isNotEmpty) {
      payload['commandKey'] = commandKey;
    }
    if (mapType != null && mapType.isNotEmpty) {
      payload['mapType'] = mapType;
    }
    final data = await _postJson('/api/fullstate/auto_map/start', payload);
    if (data is Map<String, dynamic>) {
      return data;
    }
    throw Exception('Invalid auto_map/start response');
  }

  Future<Map<String, dynamic>?> fullStateAutoMapResult({
    required String hubId,
    String? requestId,
    String? mapType,
  }) async {
    final data = await _getJson(
      '/api/fullstate/auto_map/result',
      query: {'hubId': hubId, 'requestId': requestId, 'mapType': mapType},
    );
    if (data is Map<String, dynamic>) {
      final mapped = data['data'];
      if (mapped is Map<String, dynamic>) {
        return mapped;
      }
      if (mapped is Map) {
        return Map<String, dynamic>.from(mapped);
      }
      return null;
    }
    return null;
  }

  Future<Map<String, dynamic>> fullStateAutoMapStop({
    required String hubId,
    String? requestId,
    String? mapType,
  }) async {
    final payload = <String, dynamic>{'hubId': hubId};
    if (requestId != null && requestId.isNotEmpty) {
      payload['requestId'] = requestId;
    }
    if (mapType != null && mapType.isNotEmpty) {
      payload['mapType'] = mapType;
    }
    final data = await _postJson('/api/fullstate/auto_map/stop', payload);
    if (data is Map<String, dynamic>) {
      return data;
    }
    throw Exception('Invalid auto_map/stop response');
  }

  Future<void> send({
    required String deviceId,
    required String commandKey,
    Map<String, dynamic>? extra,
  }) async {
    final payload = <String, dynamic>{
      'deviceId': deviceId,
      'commandKey': commandKey,
    };
    if (extra != null && extra.isNotEmpty) {
      payload['extra'] = extra;
    }
    await _postJson('/api/send', payload);
  }

  Future<void> sendLearned({
    required String deviceId,
    required String commandKey,
  }) async {
    await _postJson('/api/send_learned', {
      'deviceId': deviceId,
      'commandKey': commandKey,
    });
  }

  Future<Set<String>> fetchCommandKeys(String deviceId) async {
    final formats = await fetchCommandFormats(deviceId);
    return formats.keys.toSet();
  }

  Future<Map<String, String>> fetchCommandFormats(String deviceId) async {
    final data = await _getJson('/api/commands', query: {'deviceId': deviceId});
    final items = _extractList(data);
    final formats = <String, String>{};
    for (final item in items) {
      final key = item['commandKey'] ?? item['command_key'] ?? item['key'];
      if (key != null && key.toString().isNotEmpty) {
        final format = (item['irFormat'] ?? item['ir_format'] ?? '')
            .toString()
            .toLowerCase();
        formats[key.toString()] = format;
      }
    }
    return formats;
  }

  Future<List<String>> fetchVoiceCandidates(String deviceId) async {
    final data = await _getJson('/api/commands', query: {'deviceId': deviceId});
    final items = _extractList(data);
    final formatsByKey = <String, String>{};
    for (final item in items) {
      final key = item['commandKey'] ?? item['command_key'] ?? item['key'];
      final irFormat = (item['irFormat'] ?? item['ir_format'] ?? '')
          .toString()
          .toLowerCase();
      if (key == null || key.toString().isEmpty) continue;
      if (irFormat != 'raw' && irFormat != 'protocol') continue;
      final commandKey = key.toString();
      final existing = formatsByKey[commandKey];
      if (existing == null || (existing != 'raw' && irFormat == 'raw')) {
        formatsByKey[commandKey] = irFormat;
      }
    }
    int priority(String key) {
      final token = key.trim().toLowerCase();
      if (token == 'power_on' || token == 'turn_on' || token == 'on') return 0;
      if (token == 'power_off' || token == 'turn_off' || token == 'off') {
        return 1;
      }
      if (token.contains('power')) return 2;
      if (token.startsWith('cool_') || token.startsWith('auto_')) return 3;
      return 9;
    }

    final keys = formatsByKey.keys.toList()
      ..sort((a, b) {
        final pa = priority(a);
        final pb = priority(b);
        if (pa != pb) return pa.compareTo(pb);
        final fa = formatsByKey[a] ?? '';
        final fb = formatsByKey[b] ?? '';
        if (fa != fb) {
          if (fa == 'raw') return -1;
          if (fb == 'raw') return 1;
        }
        return a.compareTo(b);
      });
    return keys;
  }

  Future<Map<String, dynamic>?> fetchVoiceMap(String hubId) async {
    final data = await _getJson('/api/voice_map', query: {'hubId': hubId});
    if (data is Map<String, dynamic>) {
      final mapped = data['data'];
      if (mapped is Map<String, dynamic>) {
        return mapped;
      }
    }
    return null;
  }

  Future<Map<String, dynamic>> saveVoiceMap({
    required String deviceId,
    required String voiceOnCommandKey,
    required String voiceOffCommandKey,
  }) async {
    final data = await _postJson('/api/voice_map', {
      'deviceId': deviceId,
      'voiceOnCommandKey': voiceOnCommandKey,
      'voiceOffCommandKey': voiceOffCommandKey,
    });
    if (data is Map<String, dynamic>) {
      return data;
    }
    throw Exception('Invalid voice_map response');
  }

  Future<Map<String, dynamic>?> fetchAckByRequest({
    required String deviceId,
    required String requestId,
  }) async {
    final data = await _getJson(
      '/api/ack/request',
      query: {'deviceId': deviceId, 'requestId': requestId},
    );
    if (data is Map<String, dynamic>) {
      final mapped = data['data'];
      if (mapped is Map<String, dynamic>) {
        return mapped;
      }
    }
    return null;
  }

  Future<void> deleteDevice(String deviceId) async {
    await _deleteJson('/api/devices/$deviceId');
  }

  // ================== OTA APIs ==================

  /// Lấy danh sách firmware có sẵn trên server
  Future<List<FirmwareInfo>> fetchFirmwareList() async {
    final data = await _getJson('/api/ota/list');
    if (data is Map<String, dynamic>) {
      final files = data['files'];
      if (files is List) {
        return files
            .whereType<Map<String, dynamic>>()
            .map(FirmwareInfo.fromJson)
            .toList()
          ..sort((a, b) => b.modified.compareTo(a.modified));
      }
    }
    return [];
  }

  /// Trigger OTA update cho device
  Future<OtaTriggerResult> triggerOta({
    required String hubId,
    required String serverIp,
    String? version,
  }) async {
    try {
      final payload = <String, dynamic>{'server_ip': serverIp};
      if (version != null && version.isNotEmpty) {
        payload['version'] = version;
      }

      final data = await _postJson('/api/ota/trigger/$hubId', payload);
      if (data is Map<String, dynamic>) {
        return OtaTriggerResult(
          success: true,
          requestId: data['request_id']?.toString() ?? '',
          deviceId: data['device_id']?.toString() ?? hubId,
          firmwareUrl: data['firmware_url']?.toString() ?? '',
          md5: data['md5']?.toString() ?? '',
        );
      }
      return OtaTriggerResult.error('Invalid response');
    } catch (e) {
      return OtaTriggerResult.error(e.toString());
    }
  }

  /// Xóa firmware cũ
  Future<bool> deleteFirmware(String filename) async {
    try {
      await _deleteJson('/api/ota/delete/$filename');
      return true;
    } catch (e) {
      return false;
    }
  }
}
