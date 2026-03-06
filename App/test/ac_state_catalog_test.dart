import 'package:app/data/ac_state_catalog.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('AcStateCatalog', () {
    test('parses extended full-state command keys', () {
      final keys = <String>{
        'cool_25c_fan_quiet',
        'auto_24c_fan_auto',
        'auto_dehumidify_24c_fan_auto',
        'fan_fan_high',
      };

      final catalog = AcStateCatalog.fromKeys(keys);
      expect(catalog, isNotNull);

      expect(catalog!.frameKeys.contains('cool_25c_fan_quiet'), isTrue);
      expect(catalog.frameKeys.contains('auto_24c_fan_auto'), isTrue);
      expect(
        catalog.frameKeys.contains('auto_dehumidify_24c_fan_auto'),
        isTrue,
      );
      expect(catalog.frameKeys.contains('fan_fan_high'), isTrue);
    });

    test('keyFor returns exact key for mode/temp/fan selection', () {
      final keys = <String>{
        'cool_25c_fan_quiet',
        'cool_25c_fan_high',
        'auto_24c_fan_auto',
        'fan_fan_high',
      };

      final catalog = AcStateCatalog.fromKeys(keys);
      expect(catalog, isNotNull);

      expect(
        catalog!.keyFor(mode: 'cool', temp: 25, fan: 'quiet'),
        'cool_25c_fan_quiet',
      );
      expect(
        catalog.keyFor(mode: 'cool', temp: 25, fan: 'high'),
        'cool_25c_fan_high',
      );
      expect(
        catalog.keyFor(mode: 'auto', temp: 24, fan: 'auto'),
        'auto_24c_fan_auto',
      );
      expect(
        catalog.keyFor(mode: 'fan', temp: null, fan: 'high'),
        'fan_fan_high',
      );
    });

    test('keeps compatibility for legacy auto/dry keys', () {
      final keys = <String>{
        'auto_24c',
        'dry_25c',
        'cool_24c_fan_auto',
        'fan_fan_auto',
      };

      final catalog = AcStateCatalog.fromKeys(keys);
      expect(catalog, isNotNull);

      expect(catalog!.frameKeys.contains('auto_24c'), isTrue);
      expect(catalog.frameKeys.contains('dry_25c'), isTrue);
      expect(catalog.keyFor(mode: 'auto', temp: 24, fan: 'auto0'), 'auto_24c');
      expect(catalog.keyFor(mode: 'dry', temp: 25, fan: 'auto0'), 'dry_25c');
    });
  });
}
