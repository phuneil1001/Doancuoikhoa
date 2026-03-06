import 'package:app/models/ac_fullstate_meta.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('AcFullStateMeta parses features and swing positions', () {
    final meta = AcFullStateMeta.fromJson({
      'features': {
        'sleep': {
          'label_vi': 'Ngu',
          'type': 'toggle',
          'setter': 'setSleep',
          'values': {'on': true, 'off': false},
        },
      },
      'swing_v_positions': {
        'off': {'value': '0x00', 'label_vi': 'Dao doc: Tat'},
      },
      'swing_h_positions': {
        'left': {'value': '0x01', 'label_vi': 'Dao ngang: Trai'},
      },
      'special_commands': {
        'cmd_sleep': {'value': '0x1234', 'label_vi': 'Ngu'},
      },
    });

    expect(meta.features['sleep']?.label, 'Ngu');
    expect(meta.features['sleep']?.type, 'toggle');
    expect(meta.features['sleep']?.setter, 'setSleep');
    expect(meta.features['sleep']?.values['on'], isTrue);
    expect(meta.features['sleep']?.values['off'], isFalse);
    expect(meta.swingVPositions['off']?.value, '0x00');
    expect(meta.swingHPositions['left']?.label, 'Dao ngang: Trai');
    expect(meta.specialCommands['cmd_sleep']?.label, 'Ngu');
    expect(meta.isEmpty, isFalse);
  });
}
