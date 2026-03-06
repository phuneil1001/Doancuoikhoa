import 'package:flutter/material.dart';

class CommandDefinition {
  final String key;
  final String label;
  final IconData icon;

  const CommandDefinition({
    required this.key,
    required this.label,
    required this.icon,
  });
}

const fanCommands = <CommandDefinition>[
  CommandDefinition(key: 'power', label: 'Nguồn', icon: Icons.power_settings_new),
  CommandDefinition(key: 'mode', label: 'Chế độ', icon: Icons.tune),
  CommandDefinition(key: 'speed_up', label: 'Tốc độ +', icon: Icons.arrow_upward),
  CommandDefinition(key: 'speed_down', label: 'Tốc độ -', icon: Icons.arrow_downward),
  CommandDefinition(key: 'timer', label: 'Hẹn giờ', icon: Icons.timer),
  CommandDefinition(key: 'swing', label: 'Chuyển', icon: Icons.sync_alt),
  CommandDefinition(key: 'extra', label: 'Thêm', icon: Icons.add_circle_outline),
];

const acCommands = <CommandDefinition>[
  CommandDefinition(key: 'power_on', label: 'Bật', icon: Icons.power_settings_new),
  CommandDefinition(key: 'power_off', label: 'Tắt', icon: Icons.power_settings_new),
  CommandDefinition(key: 'temp_up', label: 'Tăng nhiệt', icon: Icons.arrow_upward),
  CommandDefinition(key: 'temp_down', label: 'Giảm nhiệt', icon: Icons.arrow_downward),
  CommandDefinition(key: 'mode', label: 'Chế độ', icon: Icons.ac_unit),
  CommandDefinition(key: 'fan_speed', label: 'Tốc độ quạt', icon: Icons.air),
  CommandDefinition(key: 'swing', label: 'Hướng gió', icon: Icons.swap_vert),
  CommandDefinition(key: 'sleep', label: 'Ngủ', icon: Icons.nights_stay),
  CommandDefinition(key: 'timer', label: 'Hẹn giờ', icon: Icons.timer),
  CommandDefinition(key: 'extra', label: 'Thêm', icon: Icons.add_circle_outline),
];

const tvCommands = <CommandDefinition>[
  CommandDefinition(key: 'power', label: 'Power', icon: Icons.power_settings_new),
  CommandDefinition(key: 'mute', label: 'Mute', icon: Icons.volume_off),
  CommandDefinition(key: 'up', label: 'Lên', icon: Icons.keyboard_arrow_up),
  CommandDefinition(key: 'down', label: 'Xuống', icon: Icons.keyboard_arrow_down),
  CommandDefinition(key: 'left', label: 'Trái', icon: Icons.keyboard_arrow_left),
  CommandDefinition(key: 'right', label: 'Phải', icon: Icons.keyboard_arrow_right),
  CommandDefinition(key: 'ok', label: 'OK', icon: Icons.check_circle_outline),
  CommandDefinition(key: 'vol_up', label: 'Vol +', icon: Icons.volume_up),
  CommandDefinition(key: 'vol_down', label: 'Vol -', icon: Icons.volume_down),
  CommandDefinition(key: 'ch_up', label: 'CH +', icon: Icons.keyboard_double_arrow_up),
  CommandDefinition(key: 'ch_down', label: 'CH -', icon: Icons.keyboard_double_arrow_down),
  CommandDefinition(key: 'menu', label: 'Menu', icon: Icons.menu),
  CommandDefinition(key: 'home', label: 'Home', icon: Icons.home),
  CommandDefinition(key: 'back', label: 'Back', icon: Icons.arrow_back),
  CommandDefinition(key: 'keyboard', label: 'Bàn phím', icon: Icons.keyboard),
  CommandDefinition(key: 'apps', label: 'Apps', icon: Icons.apps),
];
