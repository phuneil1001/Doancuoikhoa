import 'package:flutter/foundation.dart';

class LogEntry {
  final DateTime time;
  final String message;
  final LogLevel level;

  const LogEntry({
    required this.time,
    required this.message,
    required this.level,
  });
}

enum LogLevel { info, warning, error }

class LogState extends ChangeNotifier {
  final List<LogEntry> _entries = [];

  List<LogEntry> get entries => List.unmodifiable(_entries);

  void addInfo(String message) {
    _add(message, LogLevel.info);
  }

  void addWarning(String message) {
    _add(message, LogLevel.warning);
  }

  void addError(String message) {
    _add(message, LogLevel.error);
  }

  void clear() {
    _entries.clear();
    notifyListeners();
  }

  void _add(String message, LogLevel level) {
    _entries.insert(0, LogEntry(time: DateTime.now(), message: message, level: level));
    if (_entries.length > 200) {
      _entries.removeLast();
    }
    notifyListeners();
  }
}
