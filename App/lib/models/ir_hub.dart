class IrHub {
  final String hubId;
  final String name;
  final String mqttTopic;
  final DateTime? lastSeen;
  final String status;

  const IrHub({
    required this.hubId,
    required this.name,
    required this.mqttTopic,
    required this.lastSeen,
    required this.status,
  });

  factory IrHub.fromJson(Map<String, dynamic> json) {
    String readString(List<String> keys, {String fallback = ''}) {
      for (final key in keys) {
        final value = json[key];
        if (value != null && value.toString().isNotEmpty) {
          return value.toString();
        }
      }
      return fallback;
    }

    DateTime? parseDate(dynamic value) {
      if (value == null) return null;
      if (value is int) {
        if (value > 1000000000000) {
          return DateTime.fromMillisecondsSinceEpoch(value, isUtc: true).toLocal();
        }
        return DateTime.fromMillisecondsSinceEpoch(value * 1000, isUtc: true).toLocal();
      }
      if (value is double) {
        final asInt = value.toInt();
        if (asInt > 1000000000000) {
          return DateTime.fromMillisecondsSinceEpoch(asInt, isUtc: true).toLocal();
        }
        return DateTime.fromMillisecondsSinceEpoch(asInt * 1000, isUtc: true).toLocal();
      }
      if (value is String) {
        return DateTime.tryParse(value)?.toLocal();
      }
      return null;
    }

    final onlineValue = json['online'];
    final statusValue = readString(['status'], fallback: '');
    final derivedStatus = onlineValue is bool ? (onlineValue ? 'online' : 'offline') : statusValue;

    return IrHub(
      hubId: readString(['hub_id', 'hubId', 'deviceId', 'id']),
      name: readString(['name'], fallback: 'Smart IR'),
      mqttTopic: readString(['mqtt_topic', 'mqttTopic', 'topic']),
      lastSeen: parseDate(json['last_seen'] ?? json['lastSeen']),
      status: derivedStatus,
    );
  }

  bool isOnline({Duration threshold = const Duration(seconds: 30)}) {
    if (status.isNotEmpty) {
      return status.toLowerCase() == 'online';
    }
    if (lastSeen == null) return false;
    return DateTime.now().difference(lastSeen!) <= threshold;
  }
}
