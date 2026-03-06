import 'package:flutter/foundation.dart';

import '../models/device.dart';
import '../services/api_client.dart';

class DevicesState extends ChangeNotifier {
  ApiClient? _api;
  final Map<String, List<Device>> _devicesByHub = {};
  final Map<String, bool> _loadingByHub = {};
  final Map<String, String?> _errorByHub = {};

  void updateApi(ApiClient api) {
    _api = api;
  }

  List<Device> devicesForHub(String hubId) => _devicesByHub[hubId] ?? [];
  bool isLoading(String hubId) => _loadingByHub[hubId] ?? false;
  String? errorForHub(String hubId) => _errorByHub[hubId];

  Future<void> loadDevices(String hubId) async {
    final api = _api;
    if (api == null) return;
    _loadingByHub[hubId] = true;
    _errorByHub[hubId] = null;
    notifyListeners();
    try {
      final devices = await api.fetchDevices(hubId: hubId);
      _devicesByHub[hubId] = devices;
    } catch (e) {
      _errorByHub[hubId] = e.toString();
    } finally {
      _loadingByHub[hubId] = false;
      notifyListeners();
    }
  }

  Future<Device?> refreshDevice(String deviceId, {String? hubId}) async {
    final api = _api;
    if (api == null) return null;
    try {
      final devices = await api.fetchDevices(deviceId: deviceId, hubId: hubId);
      if (devices.isEmpty) return null;
      final device = devices.first;
      if (hubId != null) {
        final list = _devicesByHub[hubId] ?? [];
        _devicesByHub[hubId] = [
          device,
          ...list.where((item) => item.deviceId != device.deviceId),
        ];
      }
      notifyListeners();
      return device;
    } catch (_) {
      return null;
    }
  }

  void upsertDevice(Device device) {
    final list = _devicesByHub[device.hubId] ?? [];
    _devicesByHub[device.hubId] = [
      device,
      ...list.where((item) => item.deviceId != device.deviceId),
    ];
    notifyListeners();
  }

  void removeDevice(String hubId, String deviceId) {
    final list = _devicesByHub[hubId] ?? [];
    _devicesByHub[hubId] = list
        .where((item) => item.deviceId != deviceId)
        .toList();
    notifyListeners();
  }

  void clearHub(String hubId) {
    _devicesByHub.remove(hubId);
    _loadingByHub.remove(hubId);
    _errorByHub.remove(hubId);
    notifyListeners();
  }
}
