import 'package:flutter/foundation.dart';

import '../models/device.dart';
import '../models/preset.dart';
import '../services/api_client.dart';

class PresetsState extends ChangeNotifier {
  ApiClient? _api;
  final Map<DeviceType, List<Preset>> _presetsByType = {};
  final Map<DeviceType, bool> _loadingByType = {};
  final Map<DeviceType, String?> _errorByType = {};

  void updateApi(ApiClient api) {
    _api = api;
  }

  List<Preset> presetsFor(DeviceType type) => _presetsByType[type] ?? [];
  bool isLoading(DeviceType type) => _loadingByType[type] ?? false;
  String? errorFor(DeviceType type) => _errorByType[type];

  Future<void> loadPresets(DeviceType type) async {
    final api = _api;
    if (api == null) return;
    _loadingByType[type] = true;
    _errorByType[type] = null;
    notifyListeners();
    try {
      _presetsByType[type] = await api.fetchPresets(type);
    } catch (e) {
      _errorByType[type] = e.toString();
    } finally {
      _loadingByType[type] = false;
      notifyListeners();
    }
  }
}
