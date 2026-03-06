import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/device.dart';
import '../services/api_client.dart';
import '../widgets/app_scaffold.dart';
import '../widgets/command_button.dart';
import 'learn_command_screen.dart';

class ControlFanScreen extends StatelessWidget {
  final Device device;

  const ControlFanScreen({super.key, required this.device});

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: device.name,
      actions: [
        IconButton(
          icon: const Icon(Icons.school),
          onPressed: device.isPreset
              ? null
              : () {
                  Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => LearnCommandScreen(device: device)),
                  );
                },
        ),
      ],
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            const Icon(Icons.air, size: 80),
            const SizedBox(height: 16),
            GridView.count(
              shrinkWrap: true,
              crossAxisCount: 3,
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              children: [
                CommandButton(label: 'Nguồn', icon: Icons.power_settings_new, onTap: () => _send(context, 'power'), primary: true),
                CommandButton(label: 'Chế độ', icon: Icons.tune, onTap: () => _send(context, 'mode')),
                CommandButton(label: 'Tốc độ +', icon: Icons.arrow_upward, onTap: () => _send(context, 'speed_up')),
                CommandButton(label: 'Tốc độ -', icon: Icons.arrow_downward, onTap: () => _send(context, 'speed_down')),
                CommandButton(label: 'Hẹn giờ', icon: Icons.timer, onTap: () => _send(context, 'timer')),
                CommandButton(label: 'Chuyển', icon: Icons.sync_alt, onTap: () => _send(context, 'swing')),
                CommandButton(label: 'Thêm', icon: Icons.add_circle_outline, onTap: () => _send(context, 'extra')),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _send(BuildContext context, String commandKey) async {
    final api = context.read<ApiClient>();
    try {
      if (device.isPreset) {
        await api.send(deviceId: device.deviceId, commandKey: commandKey);
      } else {
        await api.sendLearned(deviceId: device.deviceId, commandKey: commandKey);
      }
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Da gui lenh $commandKey')),
      );
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Gui lenh that bai: $e')),
      );
    }
  }
}
