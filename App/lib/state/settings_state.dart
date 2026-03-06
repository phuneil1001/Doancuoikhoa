import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

class SettingsState extends ChangeNotifier {
  SettingsState(this._prefs) {
    _apiBaseUrl = _prefs.getString(_keyApiBaseUrl) ?? '';
    _mqttBroker = _prefs.getString(_keyMqttBroker) ?? '';
    _mqttUser = _prefs.getString(_keyMqttUser) ?? '';
    _mqttPass = _prefs.getString(_keyMqttPass) ?? '';
  }

  final SharedPreferences _prefs;

  static const _keyApiBaseUrl = 'api_base_url';
  static const _keyMqttBroker = 'mqtt_broker';
  static const _keyMqttUser = 'mqtt_user';
  static const _keyMqttPass = 'mqtt_pass';

  String _apiBaseUrl = '';
  String _mqttBroker = '';
  String _mqttUser = '';
  String _mqttPass = '';

  String get apiBaseUrl => _apiBaseUrl;
  String get mqttBroker => _mqttBroker;
  String get mqttUser => _mqttUser;
  String get mqttPass => _mqttPass;

  Future<void> updateApiBaseUrl(String value) async {
    _apiBaseUrl = value.trim();
    await _prefs.setString(_keyApiBaseUrl, _apiBaseUrl);
    notifyListeners();
  }

  Future<void> updateMqttBroker(String value) async {
    _mqttBroker = value.trim();
    await _prefs.setString(_keyMqttBroker, _mqttBroker);
    notifyListeners();
  }

  Future<void> updateMqttUser(String value) async {
    _mqttUser = value.trim();
    await _prefs.setString(_keyMqttUser, _mqttUser);
    notifyListeners();
  }

  Future<void> updateMqttPass(String value) async {
    _mqttPass = value;
    await _prefs.setString(_keyMqttPass, _mqttPass);
    notifyListeners();
  }
}
