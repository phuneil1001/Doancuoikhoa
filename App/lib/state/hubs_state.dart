import 'package:flutter/foundation.dart';

import '../models/ir_hub.dart';
import '../services/api_client.dart';

class HubsState extends ChangeNotifier {
  ApiClient? _api;
  bool isLoading = false;
  String? error;
  List<IrHub> hubs = [];

  void updateApi(ApiClient api) {
    _api = api;
  }

  Future<void> refresh() async {
    final api = _api;
    if (api == null) return;
    isLoading = true;
    error = null;
    notifyListeners();
    try {
      hubs = await api.fetchHubs();
    } catch (e) {
      error = e.toString();
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  Future<IrHub?> createHub({
    required String hubId,
    required String mqttTopic,
    String? name,
  }) async {
    final api = _api;
    if (api == null) return null;
    try {
      final hub = await api.createHub(
        hubId: hubId,
        mqttTopic: mqttTopic,
        name: name,
      );
      hubs = [hub, ...hubs.where((item) => item.hubId != hub.hubId)];
      notifyListeners();
      return hub;
    } catch (e) {
      error = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<bool> deleteHub(String hubId) async {
    final api = _api;
    if (api == null) return false;
    try {
      await api.deleteHub(hubId);
      hubs = hubs.where((item) => item.hubId != hubId).toList();
      error = null;
      notifyListeners();
      return true;
    } catch (e) {
      error = e.toString();
      notifyListeners();
      return false;
    }
  }

  IrHub? findHub(String hubId) {
    for (final hub in hubs) {
      if (hub.hubId == hubId) return hub;
    }
    return null;
  }
}
