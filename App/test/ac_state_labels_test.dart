import 'package:app/data/ac_state_labels.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ac state labels', () {
    test('maps known mode labels', () {
      expect(acModeLabel('auto_dehumidify'), 'Auto hút ẩm');
      expect(acModeLabel('condensation_control'), 'Chống đọng sương');
      expect(acModeLabel('quick_laundry'), 'Sấy quần áo nhanh');
    });

    test('maps known and numeric fan labels', () {
      expect(acFanLabel('auto'), 'Auto');
      expect(acFanLabel('auto2'), 'Auto 2');
      expect(acFanLabel('max'), 'Tối đa');
      expect(acFanLabel('quiet'), 'Êm');
    });

    test('falls back to title case for unknown tokens', () {
      expect(acModeLabel('super_fast_cool'), 'Super Fast Cool');
      expect(acFanLabel('super_silent'), 'Super Silent');
    });
  });
}
