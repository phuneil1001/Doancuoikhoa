String _titleCaseToken(String token) {
  final normalized = token.trim();
  if (normalized.isEmpty) return '-';
  return normalized
      .split('_')
      .where((part) => part.isNotEmpty)
      .map((part) {
        final lower = part.toLowerCase();
        return '${lower[0].toUpperCase()}${lower.substring(1)}';
      })
      .join(' ');
}

String acModeLabel(String mode) {
  const labels = <String, String>{
    'auto': 'Auto',
    'cool': 'Làm lạnh',
    'heat': 'Sưởi',
    'dry': 'Hút ẩm',
    'fan': 'Quạt',
    'dehumidify': 'Hút ẩm',
    'auto_dehumidify': 'Auto hút ẩm',
    'condensation_control': 'Chống đọng sương',
    'dry_cool': 'Làm lạnh khô',
    'quick_laundry': 'Sấy quần áo nhanh',
  };
  return labels[mode] ?? _titleCaseToken(mode);
}

String acFanLabel(String? fan) {
  if (fan == null || fan.trim().isEmpty) return '-';
  const labels = <String, String>{
    'auto': 'Auto',
    'auto0': 'Auto 0',
    'auto2': 'Auto 2',
    'lowest': 'Nhẹ nhất',
    'min': 'Nhẹ',
    'low': 'Thấp',
    'med': 'Vừa',
    'medium': 'Trung bình',
    'high': 'Cao',
    'highest': 'Cao nhất',
    'max': 'Tối đa',
    'quiet': 'Êm',
    'silent': 'Êm',
    'econo': 'Eco',
    'turbo': 'Turbo',
  };
  final normalized = fan.toLowerCase();
  final known = labels[normalized];
  if (known != null) return known;

  final autoLevel = RegExp(r'^auto(\d+)$').firstMatch(normalized);
  if (autoLevel != null) {
    return 'Auto ${autoLevel.group(1)}';
  }
  return _titleCaseToken(normalized);
}
